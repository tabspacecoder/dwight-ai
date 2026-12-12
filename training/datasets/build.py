"""Check the hand-written items and write them in the app's prompt format.

    uv run --directory app python ../training/datasets/build.py
No model is needed: distractor scenes come from keyword search only.
"""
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
from pilot_items import ANSWERABLE, UNANSWERABLE

OUTPUT = TRAINING / "data" / "scene_qa_pilot.json"


def test_scene_ids():
    return {
        f"{q['episode_id']}:{q['scene_index']}"
        for name in ("questions.json", "questions_40.json")
        for q in json.loads((REPO / "experiments" / name).read_text())
    }


def squash(text):
    return re.sub(r"\s+", " ", text).lower()


def main():
    scenes = rag.load_scenes(settings.TRANSCRIPTS_PATH)
    chunk_count = sum(len(s["chunks"]) for s in scenes.values())
    index = rag.Index(scenes, array("f", [0.0] * chunk_count))
    banned = test_scene_ids()
    rng = random.Random(31)

    def text(scene_id):
        return "".join(scenes[scene_id]["chunks"])[:rag.SCENE_CHARS]

    def distractors(question, exclude, count):
        ranked = index.rank(index.keyword_scores(question))
        pool = [s for s in ranked[:40] if s not in banned and s != exclude]
        return rng.sample(pool, count)

    def example(question, scene_ids, output, source, kind):
        context = "\n".join(f"Scene {n}:\n{text(s)}" for n, s in enumerate(scene_ids, 1))
        return {
            "input": f"{rag.INSTRUCTION}\n\n{context}\nQuestion: {question}",
            "output": output,
            "type": "scene_qa",
            "metadata": {"episode_id": source.split(":")[0], "scene_id": source, "kind": kind},
        }

    problems = []
    for scene_id, question, _, _, quote in ANSWERABLE:
        if scene_id in banned:
            problems.append(f"{scene_id}: used by a test question")
        elif squash(quote) not in squash(text(scene_id)):
            problems.append(f"{scene_id}: quote not found: {quote}")
    for field, values in (("question", [a[1] for a in ANSWERABLE] + [u[0] for u in UNANSWERABLE]),
                          ("scene", [a[0] for a in ANSWERABLE])):
        problems += [f"duplicate {field}: {v}" for v, n in Counter(values).items() if n > 1]
    if problems:
        sys.exit("\n".join(problems))

    alone = set(rng.sample(range(len(ANSWERABLE)), len(ANSWERABLE) // 4))
    examples = []
    for i, (scene_id, question, answer, remark, _) in enumerate(ANSWERABLE):
        ids = [scene_id]
        if i not in alone:
            ids += distractors(question, scene_id, 2)
            rng.shuffle(ids)
        kind = "alone" if i in alone else "with_distractors"
        examples.append(example(question, ids, f"{answer} {remark}".strip(), scene_id, kind))
    for question, reply in UNANSWERABLE:
        ids = distractors(question, None, 3)
        examples.append(example(question, ids, reply, ids[0], "no_answer"))

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(examples, indent=2, ensure_ascii=False))
    print(f"wrote {len(examples)} examples to {OUTPUT}")
    print(Counter(e["metadata"]["kind"] for e in examples))
    print("with a remark:", sum(bool(a[3]) for a in ANSWERABLE), "of", len(ANSWERABLE))
    print("longest prompt, characters:", max(len(e["input"]) for e in examples))


if __name__ == "__main__":
    main()
