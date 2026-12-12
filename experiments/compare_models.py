"""Answer questions_40.json with one model at a time, then build a blind grading sheet.

    uv run --directory app python ../experiments/compare_models.py --model "dwight q8_0@q8_0"
    uv run --directory app python ../experiments/compare_models.py --grade
"""
import argparse
import json
import os
import random
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "app"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.conf import settings

from chat import rag

MODELS = ["dwight q8_0@q8_0", "google/gemma-4-e2b", "google/gemma-4-e4b"]


def answers_path(model):
    return HERE / f"answers_{re.sub(r'[^a-z0-9]+', '_', model.lower())}.json"


def require_only_loaded(model):
    """LM Studio loads models on request, so never ask for one that is not already loaded."""
    with urllib.request.urlopen(f"{settings.LMSTUDIO_URL}/api/v0/models", timeout=10) as response:
        data = json.load(response)["data"]
    loaded = [m["id"] for m in data if m["state"] == "loaded" and m["type"] != "embeddings"]
    if loaded != [model]:
        sys.exit(f"Load only '{model}' in LM Studio. Currently loaded: {loaded}")


def ask(model, question, texts):
    context = "\n".join(f"Scene {n}:\n{t}" for n, t in enumerate(texts, 1))
    reply = rag.post("/v1/chat/completions", {
        "model": model,
        "messages": [
            {"role": "system", "content": rag.PERSONA},
            {"role": "user", "content": f"{rag.INSTRUCTION}\n\n{context}\nQuestion: {question}"},
        ],
        "temperature": 0, "max_tokens": 200, "repeat_penalty": 1.15, "reasoning_effort": "none",
    })
    return (reply["choices"][0]["message"]["content"] or "").strip().replace("\n", " ")


def searched_questions():
    """Run search once and reuse it, so every model sees the same scenes."""
    cache = HERE / "search_40.json"
    if cache.exists():
        return json.loads(cache.read_text())
    questions = json.loads((HERE / "questions_40.json").read_text())
    index = rag.load_index()
    for q in questions:
        q["target"] = f"{q['episode_id']}:{q['scene_index']}"
        q["top"] = index.search(q["question"], rag.embed([rag.QUERY_PREFIX + q["question"]])[0])
    cache.write_text(json.dumps(questions))
    return questions


def run(model):
    require_only_loaded(model)
    questions = searched_questions()
    print("search: target in top 3 for", sum(q["target"] in q["top"] for q in questions), "of", len(questions))
    index = rag.load_index()
    text = lambda scene_id: "".join(index.scenes[scene_id]["chunks"])[:rag.SCENE_CHARS]

    answers = {}
    for q in questions:
        require_only_loaded(model)
        answers[str(q["id"])] = {
            "search": ask(model, q["question"], [text(s) for s in q["top"]]),
            "given": ask(model, q["question"], [text(q["target"])]),
        }
        answers_path(model).write_text(json.dumps(answers, indent=2))
    print(f"done: {model}, {len(answers)} questions")


def grade():
    questions = searched_questions()
    answers = {m: json.loads(answers_path(m).read_text()) for m in MODELS}
    rng = random.Random(5)
    key, lines = {}, []
    for condition in ("given", "search"):
        for q in questions:
            order = rng.sample(MODELS, len(MODELS))
            key[f"{condition}:{q['id']}"] = order
            lines.append(f"[{condition} {q['id']}] {q['question']} => {q['expected']}")
            lines += [f"  {letter}: {answers[m][str(q['id'])][condition][:220]}" for letter, m in zip("ABC", order)]
    (HERE / "grading.txt").write_text("\n".join(lines))
    (HERE / "grading_key.json").write_text(json.dumps(key))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--model", choices=MODELS)
    group.add_argument("--grade", action="store_true")
    args = parser.parse_args()
    grade() if args.grade else run(args.model)
