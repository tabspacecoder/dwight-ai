"""Compare system prompts on the current Dwight model.

    uv run --directory app python ../experiments/prompt_spike.py dev    # 99 pilot examples
    uv run --directory app python ../experiments/prompt_spike.py test NAME   # the 40, current vs NAME

Scores are automatic and rough: do the expected answer's key words appear?
"""
import json
import re
import sys

from compare_models import HERE, rag, require_only_loaded, searched_questions

import os
MODEL = os.environ.get("DWIGHT_MODEL", "dwight q8_0@q8_0")
SYSTEMS = {
    "current": rag.PERSONA,
    "short": "You are Dwight Schrute from The Office.",
    "grounded": rag.PERSONA
    + " When scenes are given, take facts only from them and never invent details.",
    "careful": "You are Dwight Schrute from The Office. You pride yourself on exact facts. "
    "Quote the relevant detail from the scenes precisely, and admit it if they do not say.",
    "reader": "You answer questions about scenes accurately and briefly, speaking as Dwight Schrute.",
}
SKIP = set("a an and are as at be because but for from he her his i if in is it its me my not of on or "
           "she so that the their them they to was were will with you your then than all".split())
ADMITS = re.compile(r"don'?t (remember|know|recall|have)|do not|not (say|state|mention)|nothing|no record", re.I)


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in SKIP}


def hit(expected, answer):
    wanted = words(expected)
    return len(wanted & words(answer)) / len(wanted) >= 0.5


def ask(system, user):
    reply = rag.post("/v1/chat/completions", {
        "model": MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0, "max_tokens": 120, "repeat_penalty": 1.15, "reasoning_effort": "none",
    })
    return (reply["choices"][0]["message"]["content"] or "").strip()


def dev():
    sys.path.insert(0, str(HERE.parent / "training" / "datasets"))
    from pilot_items import ANSWERABLE

    data = json.loads((HERE.parent / "training/data/scene_qa_pilot.json").read_text())
    expected = [item[2] for item in ANSWERABLE]
    results = {}
    for name, system in SYSTEMS.items():
        answers = [ask(system, example["input"]) for example in data]
        right = sum(hit(e, a) for e, a in zip(expected, answers))
        admitted = sum(bool(ADMITS.search(a)) for a in answers[len(expected):])
        results[name] = answers
        print(f"{name:9} answered {right}/{len(expected)}   admitted not knowing {admitted}/{len(data) - len(expected)}",
              flush=True)
    (HERE / "results_prompts.json").write_text(json.dumps(results, indent=2))


def test(winner):
    index = rag.load_index()
    questions = searched_questions()
    for name in ("current", winner):
        score = {"given": 0, "search": 0}
        answers = []
        for q in questions:
            row = {"question": q["question"], "expected": q["expected"]}
            for condition, ids in (("given", [q["target"]]), ("search", q["top"])):
                context = "\n".join(
                    f"Scene {n}:\n{''.join(index.scenes[s]['chunks'])[:rag.SCENE_CHARS]}"
                    for n, s in enumerate(ids, 1))
                row[condition] = ask(SYSTEMS[name], f"{rag.INSTRUCTION}\n\n{context}\nQuestion: {q['question']}")
                score[condition] += hit(q["expected"], row[condition])
            answers.append(row)
        (HERE / f"results_prompt_test_{MODEL.split('@')[0].replace(' ', '_')}_{name}.json").write_text(json.dumps(answers, indent=2))
        print(f"{name:9} correct scene {score['given']}/40   search {score['search']}/40")


if __name__ == "__main__":
    require_only_loaded(MODEL)
    dev() if sys.argv[1] == "dev" else test(sys.argv[2])
