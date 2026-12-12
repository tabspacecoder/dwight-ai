"""Compare ways of prompting the model for plain chat (needs dwight-scene loaded alone)."""
import json
import os
import sys

from compare_models import require_only_loaded
from prompt_spike import MODEL, rag

BEAR = [{"role": "user", "text": "What kind of bear is best?"},
        {"role": "assistant", "text": "Black bears eat beets. Bears. Beets. Battlestar Galactica."}]
CASES = [
    ([], "hey Dwight, how's your day going?"),
    (BEAR, "False a black bear"),
    ([], "I think Jim is better at sales than you"),
    ([{"role": "user", "text": "Michael is the best boss ever"}, {"role": "assistant", "text": "Michael is a fine boss. I am better."}], "yea so?"),
    ([], "I'm going to tell Michael you took his stapler"),
    ([{"role": "user", "text": "Dwight what do you do on weekends?"}, {"role": "assistant", "text": "I work the farm. Harvest never sleeps."}], "that sounds boring"),
    ([], "lol"),
    ([{"role": "user", "text": "I think the best bear is a panda"}, {"role": "assistant", "text": "Pandas are not bears of consequence."}], "why not?"),
    ([], "I have a job interview tomorrow, any advice?"),
    ([], "You're fired"),
]
CHAT_RULES = (" This is a casual conversation. Reply directly to the last thing the person said, stay on "
              "the topic already being discussed, and do not ask them for more context.")


def transcript(history, message):
    lines = [f"{'Jim' if t['role'] == 'user' else 'Dwight'}: {t['text']}" for t in history]
    return "\n".join(lines + [f"Jim: {message}"])


def messages(variant, history, message):
    turns = [{"role": t["role"], "content": t["text"]} for t in history] + [{"role": "user", "content": message}]
    if variant == "A current": return [{"role": "system", "content": rag.PERSONA}] + turns, 0.5
    if variant == "B lower temp": return [{"role": "system", "content": rag.PERSONA}] + turns, 0.2
    if variant == "C chat rules": return [{"role": "system", "content": rag.PERSONA + CHAT_RULES}] + turns, 0.4
    if variant == "D short persona": return [{"role": "system", "content": "You are Dwight Schrute from The Office."}] + turns, 0.4
    if variant == "E transcript": return [{"role": "system", "content": rag.PERSONA}, {"role": "user", "content": transcript(history, message)}], 0.4
    if variant == "F transcript+rules": return [{"role": "system", "content": rag.PERSONA + CHAT_RULES}, {"role": "user", "content": transcript(history, message)}], 0.4


def main():
    require_only_loaded(MODEL)
    variants = ["A current", "B lower temp", "C chat rules", "D short persona", "E transcript", "F transcript+rules"]
    out = {}
    for i, (history, message) in enumerate(CASES, 1):
        print(f"\n[{i}] {'(after: ' + history[-1]['text'][:40] + ') ' if history else ''}{message}")
        for v in variants:
            msgs, temp = messages(v, history, message)
            text = rag.reply(msgs, temperature=temp).strip().replace("\n", " ")
            if v.startswith(("E", "F")) and text.startswith("Dwight:"):
                text = text[7:].strip()
            out[f"{i}:{v}"] = text
            print(f"  {v[:1]}: {text[:230]}")
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "chat_variants.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
