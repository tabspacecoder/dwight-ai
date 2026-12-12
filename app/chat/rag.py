"""Find relevant Office scenes and ask the Dwight model to answer from them."""

import json
import math
import re
import urllib.request
from array import array
from collections import Counter
from functools import lru_cache

from django.conf import settings

from . import tracing

CHUNK_CHARS = 1500
SCENE_CHARS = 2000
TOP_SCENES = 3
BM25_WEIGHT = 0.4
NORMALISE_TOP = 200
QUERY_PREFIX = "task: search result | query: "
DOCUMENT_PREFIX = "title: none | text: "

PERSONA = (
    "You are Dwight Schrute from the TV show The Office. "
    "You are speaking in character. Respond exactly as Dwight would — "
    "literal, intense, arrogant, loyal to Michael, competitive with Jim, "
    "and proud of your Schrute heritage, beet farm, martial arts skills, "
    "and volunteer sheriff deputy work."
)
INSTRUCTION = (
    "Read the scenes below and answer the question. Only one scene may be relevant. "
    "First state the answer from the scenes. Then add one short remark in your own "
    "style that contains no new facts."
)


def post(path, payload):
    headers = {"Content-Type": "application/json"}
    if settings.LMSTUDIO_API_KEY:
        headers["Authorization"] = f"Bearer {settings.LMSTUDIO_API_KEY}"
    request = urllib.request.Request(
        f"{settings.LMSTUDIO_URL}{path}",
        data=json.dumps(payload).encode(),
        headers=headers,
    )
    with urllib.request.urlopen(request, timeout=settings.LMSTUDIO_TIMEOUT) as response:
        return json.load(response)


def usage_of(response):
    usage = response.get("usage") or {}
    counts = {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")}
    # LM Studio reports 0 tokens for embeddings; recording nothing beats recording a false zero.
    return {key: value for key, value in counts.items() if value} or None


def embed(texts, observation=None):
    response = post("/v1/embeddings", {"model": settings.EMBEDDING_MODEL, "input": texts})
    if observation is not None:
        observation.update(usage_details=usage_of(response))
    data = response["data"]
    vectors = []
    for item in sorted(data, key=lambda d: d["index"]):
        norm = math.sqrt(sum(v * v for v in item["embedding"])) or 1.0
        vectors.append(array("f", (v / norm for v in item["embedding"])))
    return vectors


def load_scenes(path):
    """Return {scene id: {title, season, episode, chunks}} from office.json."""
    scenes = {}
    for episode in json.loads(path.read_text()):
        for index, lines in enumerate(episode["scenes"]):
            chunks = []
            current = ""
            for line in lines:
                text = re.sub(r"\s*\[.*?\]\s*", " ", line["line"]).strip()
                if not text:
                    continue
                entry = f"{line['speaker']}: {text}\n"[:CHUNK_CHARS]
                if current and len(current) + len(entry) > CHUNK_CHARS:
                    chunks.append(current)
                    current = ""
                current += entry
            if current:
                chunks.append(current)
            if chunks:
                scenes[f"{episode['id']}:{index}"] = {
                    "title": episode["title"],
                    "season": episode["season"],
                    "episode": episode["episode"],
                    "chunks": chunks,
                }
    return scenes


def build_index(progress=lambda done, total: None):
    scenes = load_scenes(settings.TRANSCRIPTS_PATH)
    chunks = [(scene_id, text) for scene_id, scene in scenes.items() for text in scene["chunks"]]

    vectors = array("f")
    for start in range(0, len(chunks), 64):
        for vector in embed([DOCUMENT_PREFIX + text for _, text in chunks[start:start + 64]]):
            vectors.extend(vector)
        progress(min(start + 64, len(chunks)), len(chunks))

    settings.INDEX_DIR.mkdir(exist_ok=True)
    (settings.INDEX_DIR / "vectors.bin").write_bytes(vectors.tobytes())
    (settings.INDEX_DIR / "scenes.json").write_text(
        json.dumps({"model": settings.EMBEDDING_MODEL, "scenes": scenes})
    )
    return len(scenes), len(chunks)


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Index:
    def __init__(self, scenes, vectors):
        self.scenes = scenes
        self.chunk_scenes = []
        self.counts = []
        for scene_id, scene in scenes.items():
            for text in scene["chunks"]:
                self.chunk_scenes.append(scene_id)
                self.counts.append(Counter(tokens(text)))
        size = len(vectors) // len(self.counts)
        self.vectors = [vectors[i * size:(i + 1) * size] for i in range(len(self.counts))]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths)
        self.frequency = Counter(word for c in self.counts for word in c)

    def keyword_scores(self, question):
        """BM25."""
        total = len(self.counts)
        words = set(tokens(question))
        scores = []
        for count, length in zip(self.counts, self.lengths):
            score = 0.0
            for word in words:
                if word in count:
                    seen = self.frequency[word]
                    idf = math.log(1 + (total - seen + 0.5) / (seen + 0.5))
                    tf = count[word]
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / self.average))
            scores.append(score)
        return scores

    def best_per_scene(self, scores):
        """Each scene's best chunk score."""
        best = {}
        for scene_id, score in zip(self.chunk_scenes, scores):
            if scene_id not in best or score > best[scene_id]:
                best[scene_id] = score
        return best

    @staticmethod
    def normalise(scores):
        """Scale so the best scene is 1 and the 200th best is 0 (the rest go below 0)."""
        top = sorted(scores.values(), reverse=True)[:NORMALISE_TOP]
        low, span = top[-1], (top[0] - top[-1]) or 1.0
        return {scene_id: (score - low) / span for scene_id, score in scores.items()}

    def search(self, question, query_vector, limit=TOP_SCENES):
        """Embedding similarity, nudged by BM25.

        Equal-weight rank fusion pushed good embedding matches out of the top 3 because many
        target scenes are one or two lines, which BM25 scores badly (see the 2026-12-11 notes
        in AGENTS.md). The embedding leads; keywords are a smaller nudge.
        """
        meaning = self.normalise(self.best_per_scene([math.sumprod(query_vector, v) for v in self.vectors]))
        keywords = self.normalise(self.best_per_scene(self.keyword_scores(question)))
        combined = {scene_id: meaning[scene_id] + BM25_WEIGHT * keywords[scene_id] for scene_id in meaning}
        return sorted(combined, key=combined.__getitem__, reverse=True)[:limit]


@lru_cache(maxsize=1)
def load_index():
    saved = json.loads((settings.INDEX_DIR / "scenes.json").read_text())
    vectors = array("f")
    vectors.frombytes((settings.INDEX_DIR / "vectors.bin").read_bytes())
    return Index(saved["scenes"], vectors)


QUESTION_WORDS = {
    "who", "whom", "whose", "what", "where", "when", "why", "how", "which", "did", "does", "do",
    "is", "are", "was", "were", "have", "has", "had", "can", "could", "would", "will", "should",
}
HISTORY_TURNS = 8


def is_factual(text):
    """A real question about the show: starts with a question word and has some substance."""
    words = re.findall(r"[a-z']+", text.lower())
    return len(words) >= 4 and words[0] in QUESTION_WORDS


def reply(messages, temperature=0.5):
    parameters = {"temperature": temperature, "max_tokens": 200, "repeat_penalty": 1.15}
    with tracing.observe("generate-answer", "generation", model=settings.CHAT_MODEL,
                         input=messages, model_parameters=parameters) as generation:
        response = post(
            "/v1/chat/completions",
            {
                "model": settings.CHAT_MODEL,
                "messages": messages,
                **parameters,
                # Thinking mode was never trained, and it skips the baked persona.
                "reasoning_effort": "none",
            },
        )
        choice = response["choices"][0]
        message = choice["message"]
        output = {"role": "assistant", "content": message["content"] or ""}
        if message.get("reasoning_content"):
            output["reasoning_content"] = message["reasoning_content"]
        generation.update(output=output, usage_details=usage_of(response),
                          metadata={"finish_reason": choice.get("finish_reason")})
    return message["content"] or ""


def chat(message, history):
    """Plain conversation: the model continues the exchange as Dwight, with no scenes."""
    recent = [
        {"role": turn["role"], "content": turn["text"]}
        for turn in history[-HISTORY_TURNS:]
    ]
    return reply([{"role": "system", "content": PERSONA}, *recent, {"role": "user", "content": message}]).strip()


FOLLOWUP_CUES = re.compile(
    r"\b(he|she|him|her|they|them|it|that|this|those|these|then|else|other|also|again|same)\b", re.I)
SCENE_ID = re.compile(r"^\d{2}-\d{2}:\d+$")


def is_followup(text, has_anchor):
    """A short message that leans on the earlier answer ("What did he say then?")."""
    if not has_anchor:
        return False
    words = re.findall(r"[a-z']+", text.lower())
    if not words:
        return False
    if len(words) <= 3:
        return words[0] in QUESTION_WORDS or words[0] in {"and", "so", "then"}
    return len(words) <= 9 and FOLLOWUP_CUES.search(text) is not None


def scene_prompt(question, scenes):
    context = "\n".join(f"Scene {n}:\n{s['text']}" for n, s in enumerate(scenes, 1))
    return f"{INSTRUCTION}\n\n{context}\nQuestion: {question}"


def scene_text(index, scene_id):
    scene = index.scenes[scene_id]
    return {**scene, "id": scene_id, "text": "".join(scene["chunks"])[:SCENE_CHARS]}


def traced_scenes(scenes):
    return [{key: scene[key] for key in ("id", "season", "episode", "title", "text")} for scene in scenes]


def retrieve(index, question):
    with tracing.observe("retrieve-scenes", "retriever", input=question,
                         metadata={"top_scenes": TOP_SCENES, "bm25_weight": BM25_WEIGHT}) as retrieval:
        with tracing.observe("embed-query", "embedding", model=settings.EMBEDDING_MODEL,
                             input=QUERY_PREFIX + question) as embedding:
            vector = embed([QUERY_PREFIX + question], embedding)[0]
        scenes = [scene_text(index, s) for s in index.search(question, vector)]
        retrieval.update(output=traced_scenes(scenes))
    return scenes


def answer(question):
    """Return (Dwight's answer, the scenes it was given)."""
    scenes = retrieve(load_index(), question)
    text = reply([
        {"role": "system", "content": PERSONA},
        {"role": "user", "content": scene_prompt(question, scenes)},
    ], temperature=0)
    return text.strip(), scenes


def followup(message, history):
    """Continue from the last scene answer, with its scenes still in the conversation."""
    index = load_index()
    anchor = max((i for i, t in enumerate(history) if t["role"] == "assistant" and t.get("scene_ids")), default=None)
    if anchor is None:
        return chat(message, history), []
    turn = history[anchor]
    ids = [s for s in turn["scene_ids"] if s in index.scenes]
    asked = turn.get("asked") or (history[anchor - 1]["text"] if anchor else "")
    with tracing.observe("retrieve-scenes", "retriever", input=message,
                         metadata={"source": "previous answer"}) as retrieval:
        scenes = [scene_text(index, s) for s in ids]
        retrieval.update(output=traced_scenes(scenes))
    messages = [
        {"role": "system", "content": PERSONA},
        {"role": "user", "content": scene_prompt(asked, scenes)},
        {"role": "assistant", "content": turn["text"]},
    ]
    messages += [{"role": t["role"], "content": t["text"]} for t in history[anchor + 1:][-HISTORY_TURNS:]]
    messages.append({"role": "user", "content": message})
    return reply(messages, temperature=0).strip(), scenes
