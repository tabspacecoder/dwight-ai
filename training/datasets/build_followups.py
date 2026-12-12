"""Build follow-up conversations: a scene question and answer, then a second question on the same scenes.

    uv run --directory app python ../training/datasets/build_followups.py
Writes training/data/followups.json (conversations without the system prompt).
"""
import glob
import importlib.util
import json
import os
import random
import re
import sys
from array import array
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent
REPO = TRAINING.parent
APP = REPO / "app"
sys.path[:0] = [str(APP), str(HERE)]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()
from django.conf import settings

from chat import rag
from final_test_items import FACTUAL, UNANSWERABLE as TEST_UNANSWERABLE

OUTPUT = TRAINING / "data" / "followups.json"


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def squash(text):
    return re.sub(r"\s+", " ", text).lower()


def main():
    blocked = {sid for sid, *_ in FACTUAL}
    for name in ("questions.json", "questions_40.json"):
        blocked |= {f"{q['episode_id']}:{q['scene_index']}" for q in json.loads((REPO / "experiments" / name).read_text())}
    test_questions = {squash(q) for _, q, *_ in FACTUAL} | {squash(q) for q in TEST_UNANSWERABLE}

    scenes = rag.load_scenes(settings.TRANSCRIPTS_PATH)
    chunks = sum(len(s["chunks"]) for s in scenes.values())
    index = rag.Index(scenes, array("f", [0.0] * chunks))
    rng = random.Random(55)
    text = lambda sid: "".join(scenes[sid]["chunks"])[:rag.SCENE_CHARS]

    firsts = {}
    for path in [HERE / "pilot_items.py", *sorted(HERE.glob("scene_items_*.py"))]:
        for sid, question, answer, remark, _ in load(path).ANSWERABLE:
            firsts[sid] = (question, f"{answer} {remark}".strip())

    answerable, unanswerable = [], []
    for path in sorted(glob.glob(str(HERE / "followup_items_*.py"))):
        module = load(path)
        answerable += module.FOLLOWUPS
        unanswerable += getattr(module, "UNANSWERABLE_FOLLOWUPS", [])

    problems, seen = [], set()
    for sid, question, answer, remark, quote in answerable:
        if sid in blocked or sid not in firsts:
            problems.append(f"{sid}: held out or no first question")
        elif squash(quote) not in squash(text(sid)):
            problems.append(f"{sid}: quote not in scene: {quote}")
        if (sid, squash(question)) in seen:
            problems.append(f"{sid}: duplicate follow-up")
        seen.add((sid, squash(question)))
        if squash(question) in test_questions:
            problems.append(f"matches a test question: {question}")
    for sid, question, reply in unanswerable:
        if sid in blocked or sid not in firsts:
            problems.append(f"{sid}: held out or no first question")
    if problems:
        sys.exit("\n".join(problems))

    def distractors(question, exclude):
        pool = [s for s in index.rank(index.keyword_scores(question))[:40] if s not in blocked and s != exclude]
        return rng.sample(pool, 2)

    def conversation(sid, follow_question, follow_answer, kind):
        first_question, first_answer = firsts[sid]
        ids = [sid] + distractors(first_question, sid)
        rng.shuffle(ids)
        context = "\n".join(f"Scene {n}:\n{text(s)}" for n, s in enumerate(ids, 1))
        return {
            "conversations": [
                {"role": "user", "content": f"{rag.INSTRUCTION}\n\n{context}\nQuestion: {first_question}"},
                {"role": "assistant", "content": first_answer},
                {"role": "user", "content": follow_question},
                {"role": "assistant", "content": follow_answer},
            ],
            "type": "followup",
            "metadata": {"episode_id": sid.split(":")[0], "scene_id": sid, "kind": kind},
        }

    examples = [conversation(sid, q, f"{a} {r}".strip(), "answer") for sid, q, a, r, _ in answerable]
    examples += [conversation(sid, q, reply, "no_answer") for sid, q, reply in unanswerable]
    rng.shuffle(examples)
    OUTPUT.write_text(json.dumps(examples, indent=1, ensure_ascii=False))
    print(f"{len(examples)} follow-up conversations -> {OUTPUT}", dict(Counter(e["metadata"]["kind"] for e in examples)))
    print("longest, characters:", max(sum(len(m["content"]) for m in e["conversations"]) for e in examples))


if __name__ == "__main__":
    main()
