#!/usr/bin/env python3
"""Throwaway test: answer each question from the top 3 scenes that search found.

Run search_spike.py first, then:
    python3 experiments/e2e_spike.py --url http://127.0.0.1:12345 --model <model id>
"""

import argparse
import json

from run_spike import HERE, ask
from search_spike import load_chunks

SEARCH = "embeddinggemma-300m + keywords"
INSTRUCTION = (
    "Read the scenes below and answer the question. Only one scene may be relevant. "
    "First state the answer from the scenes. Then add one short remark in your own "
    "style that contains no new facts."
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:1234")
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    base = args.url.rstrip("/").removesuffix("/v1")

    scenes = {}
    for key, text in load_chunks():
        scenes[key] = scenes.get(key, "") + text

    questions = json.loads((HERE / "questions.json").read_text())
    top = json.loads((HERE / "search_results.json").read_text())[SEARCH]["top5"]
    results = []
    for q, ranked in zip(questions, top):
        keys = [tuple(key) for key in ranked[:3]]
        context = "\n".join(f"Scene {n}:\n{scenes[key][:2000]}" for n, key in enumerate(keys, 1))
        answer = ask(base, args.model, f"{INSTRUCTION}\n\n{context}\nQuestion: {q['question']}", True)
        found = (q["episode_id"], q["scene_index"]) in keys
        results.append({"id": q["id"], "question": q["question"], "target_in_top3": found, "answer": answer})
        print(f"{q['id']} [scene found: {found}] {q['question']}\n   {answer}")

    (HERE / "results_e2e.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
