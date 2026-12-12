#!/usr/bin/env python3
"""Throwaway test: does the model use a transcript passage placed in the prompt?

Run with LM Studio's server started:
    python3 experiments/run_spike.py --url http://localhost:1234 --model <model id>
"""

import argparse
import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent

# LM Studio may ignore the persona baked into the chat template, so send it explicitly.
PERSONA = (
    "You are Dwight Schrute from the TV show The Office. "
    "You are speaking in character. Respond exactly as Dwight would — "
    "literal, intense, arrogant, loyal to Michael, competitive with Jim, "
    "and proud of your Schrute heritage, beet farm, martial arts skills, "
    "and volunteer sheriff deputy work."
)


def call(url, payload=None):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def ask(base, model, text, persona):
    messages = [{"role": "user", "content": text}]
    if persona:
        messages.insert(0, {"role": "system", "content": PERSONA})
    reply = call(
        f"{base}/v1/chat/completions",
        {
            "model": model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": 200,
            "repeat_penalty": 1.15,
            # Thinking mode was never trained, and it skips the baked persona.
            "reasoning_effort": "none",
        },
    )
    return (reply["choices"][0]["message"]["content"] or "").strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:1234")
    parser.add_argument("--model", help="Model id. Defaults to the first one listed.")
    parser.add_argument("--no-persona", action="store_true", help="Send no system prompt.")
    parser.add_argument("--strict", action="store_true", help="Forbid added details.")
    parser.add_argument("--balanced", action="store_true", help="Fact first, then one remark.")
    args = parser.parse_args()

    base = args.url.rstrip("/").removesuffix("/v1")
    model = args.model or call(f"{base}/v1/models")["data"][0]["id"]
    persona = not args.no_persona
    print(f"Model: {model} | persona sent: {persona}")

    instruction = "Use this scene from The Office to answer the question."
    if args.strict:
        instruction = (
            "Answer the question using only the scene below, in one short sentence, "
            "in your own voice. Add no detail that is not in the scene. "
            "If the scene does not say, say you do not remember."
        )

    if args.balanced:
        instruction = (
            "Read the scene below and answer the question. First state the answer "
            "from the scene. Then add one short remark in your own style that "
            "contains no new facts."
        )

    questions = json.loads((HERE / "questions.json").read_text())
    hits = {"without_passage": 0, "with_passage": 0}
    results = []
    for q in questions:
        prompts = {
            "without_passage": q["question"],
            "with_passage": (
                f"{instruction}\n\n"
                f"{q['passage']}\n\nQuestion: {q['question']}"
            ),
        }
        row = {"id": q["id"], "question": q["question"]}
        for name, prompt in prompts.items():
            answer = ask(base, model, prompt, persona)
            hits[name] += any(word in answer.lower() for word in q["expected_any"])
            row[name] = answer
        results.append(row)
        print(json.dumps(row, indent=2, ensure_ascii=False))

    suffix = ("" if persona else "_no_persona") + ("_strict" if args.strict else "") + ("_balanced" if args.balanced else "")
    output = HERE / f"results{suffix}.json"
    output.write_text(
        json.dumps({"model": model, "results": results}, indent=2, ensure_ascii=False)
    )
    print(f"Keyword hits out of {len(questions)}: {hits}")


if __name__ == "__main__":
    main()
