#!/usr/bin/env python3
"""Throwaway test: can search find the right scene for each question?

    python3 experiments/search_spike.py --url http://127.0.0.1:12345
"""

import argparse
import json
import math
import re
import urllib.request
from array import array
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHUNK_CHARS = 1500

# Each embedding model expects its own query and document prefixes.
MODELS = {
    "text-embedding-embeddinggemma-300m": ("task: search result | query: ", "title: none | text: "),
    "text-embedding-nomic-embed-text-v1.5": ("search_query: ", "search_document: "),
}


def load_chunks():
    """Return (scene key, text) pairs, splitting long scenes on line boundaries."""
    episodes = json.loads((HERE.parent.parent / "office.json").read_text())
    chunks = []
    for episode in episodes:
        for index, scene in enumerate(episode["scenes"]):
            key = (episode["id"], index)
            current = ""
            for line in scene:
                text = re.sub(r"\s*\[.*?\]\s*", " ", line["line"]).strip()
                if not text:
                    continue
                entry = f"{line['speaker']}: {text}\n"[:CHUNK_CHARS]
                if current and len(current) + len(entry) > CHUNK_CHARS:
                    chunks.append((key, current))
                    current = ""
                current += entry
            if current:
                chunks.append((key, current))
    return chunks


def embed(url, model, texts):
    request = urllib.request.Request(
        f"{url}/v1/embeddings",
        data=json.dumps({"model": model, "input": texts}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        data = json.load(response)["data"]
    vectors = []
    for item in sorted(data, key=lambda d: d["index"]):
        norm = math.sqrt(sum(v * v for v in item["embedding"])) or 1.0
        vectors.append(array("f", (v / norm for v in item["embedding"])))
    return vectors


def embedding_scores(url, model, chunks, questions):
    query_prefix, doc_prefix = MODELS[model]
    documents = []
    for start in range(0, len(chunks), 64):
        batch = [doc_prefix + text for _, text in chunks[start:start + 64]]
        documents.extend(embed(url, model, batch))
    queries = embed(url, model, [query_prefix + q["question"] for q in questions])
    return [[math.sumprod(query, doc) for doc in documents] for query in queries]


def keyword_scores(chunks, questions):
    """BM25 over the chunk text."""
    def tokens(text):
        return re.findall(r"[a-z0-9]+", text.lower())

    counts = [Counter(tokens(text)) for _, text in chunks]
    lengths = [sum(c.values()) for c in counts]
    average = sum(lengths) / len(lengths)
    frequency = Counter(word for c in counts for word in c)

    scores = []
    for question in questions:
        words = set(tokens(question["question"]))
        row = []
        for count, length in zip(counts, lengths):
            score = 0.0
            for word in words:
                if word in count:
                    idf = math.log(1 + (len(counts) - frequency[word] + 0.5) / (frequency[word] + 0.5))
                    tf = count[word]
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * length / average))
            row.append(score)
        scores.append(row)
    return scores


def rank_scenes(chunks, row):
    ranked = []
    seen = set()
    for i in sorted(range(len(row)), key=row.__getitem__, reverse=True):
        key = chunks[i][0]
        if key not in seen:
            seen.add(key)
            ranked.append(key)
    return ranked


def fuse(first, second):
    """Reciprocal rank fusion of two rankings."""
    total = Counter()
    for ranking in (first, second):
        for position, key in enumerate(ranking[:100]):
            total[key] += 1 / (60 + position)
    return [key for key, _ in total.most_common()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:1234")
    args = parser.parse_args()

    questions = json.loads((HERE / "questions.json").read_text())
    chunks = load_chunks()
    print(f"{len(chunks)} chunks from {len({k for k, _ in chunks})} scenes")

    keyword = [rank_scenes(chunks, row) for row in keyword_scores(chunks, questions)]
    rankings = {"keywords": keyword}
    for model in MODELS:
        name = model.removeprefix("text-embedding-")
        vectors = [rank_scenes(chunks, row) for row in embedding_scores(args.url, model, chunks, questions)]
        rankings[name] = vectors
        rankings[f"{name} + keywords"] = [fuse(v, k) for v, k in zip(vectors, keyword)]
        print(f"done: {name}")

    report = {}
    for name, ranked in rankings.items():
        ranks = []
        for question, scenes in zip(questions, ranked):
            target = (question["episode_id"], question["scene_index"])
            ranks.append(scenes.index(target) + 1 if target in scenes else None)
        hits = {k: sum(r is not None and r <= k for r in ranks) for k in (1, 3, 5, 20)}
        print(f"{name:34} top1={hits[1]} top3={hits[3]} top5={hits[5]} top20={hits[20]} ranks={ranks}")
        report[name] = {"ranks": ranks, "top5": [scenes[:5] for scenes in ranked]}

    (HERE / "search_results.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
