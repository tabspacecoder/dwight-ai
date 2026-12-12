"""Combine every scene_items*.py (and the pilot) into training/data/scene_qa.json, checking each quote.

    uv run --directory app python ../training/datasets/build_scene_qa.py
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

OUTPUT = TRAINING / "data" / "scene_qa.json"
PARTS = ["pilot_items.py"] + sorted(Path(p).name for p in glob.glob(str(HERE / "scene_items_*.py")))


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / name)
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
    rng = random.Random(77)
    text = lambda sid: "".join(scenes[sid]["chunks"])[:rag.SCENE_CHARS]

    def distractors(question, exclude, count):
        pool = [s for s in index.rank(index.keyword_scores(question))[:40] if s not in blocked and s != exclude]
        return rng.sample(pool, count)

    def example(question, ids, output, source, kind):
        context = "\n".join(f"Scene {n}:\n{text(s)}" for n, s in enumerate(ids, 1))
        return {"input": f"{rag.INSTRUCTION}\n\n{context}\nQuestion: {question}", "output": output,
                "type": "scene_qa", "metadata": {"episode_id": source.split(":")[0], "scene_id": source, "kind": kind}}

    answerable, unanswerable, problems = [], [], []
    for part in PARTS:
        module = load(part)
        answerable += module.ANSWERABLE
        unanswerable += module.UNANSWERABLE
    seen_q, seen_s = set(), set()
    for sid, question, answer, remark, quote in answerable:
        if sid in blocked:
            problems.append(f"{sid}: held-out scene")
        elif sid not in scenes or squash(quote) not in squash(text(sid)):
            problems.append(f"{sid}: quote not in scene: {quote}")
        for key, seen in ((squash(question), seen_q), (sid, seen_s)):
            if key in seen:
                problems.append(f"duplicate: {key[:70]}")
            seen.add(key)
        if squash(question) in test_questions:
            problems.append(f"matches a test question: {question}")
    for question, _ in unanswerable:
        if squash(question) in test_questions or squash(question) in seen_q:
            problems.append(f"duplicate or test question: {question}")
        seen_q.add(squash(question))
    if problems:
        sys.exit("\n".join(problems))

    alone = set(rng.sample(range(len(answerable)), len(answerable) // 4))
    examples = []
    for i, (sid, question, answer, remark, _) in enumerate(answerable):
        ids = [sid]
        if i not in alone:
            ids += distractors(question, sid, 2)
            rng.shuffle(ids)
        examples.append(example(question, ids, f"{answer} {remark}".strip(), sid, "alone" if i in alone else "with_distractors"))
    for question, reply in unanswerable:
        ids = distractors(question, None, 3)
        examples.append(example(question, ids, reply, ids[0], "no_answer"))
    rng.shuffle(examples)

    OUTPUT.write_text(json.dumps(examples, indent=1, ensure_ascii=False))
    print(f"{len(examples)} examples -> {OUTPUT}")
    print(dict(Counter(e["metadata"]["kind"] for e in examples)), "| parts:", PARTS)
    print("longest prompt:", max(len(e["input"]) for e in examples), "chars")


if __name__ == "__main__":
    main()
