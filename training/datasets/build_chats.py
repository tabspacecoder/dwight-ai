"""Turn Dwight's scenes into multi-turn chats: everyone else is the user, Dwight is the assistant.

    python3 training/datasets/build_chats.py
Writes training/data/chats.json. Held-out test scenes are never used.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent
REPO = TRAINING.parent
sys.path.insert(0, str(HERE))

from final_test_items import FACTUAL  # noqa: E402

OUTPUT = TRAINING / "data" / "chats.json"
MAX_EXCHANGES = 6
MIN_EXCHANGES = 2
MAX_CHARS = 2400


def clean(text):
    return re.sub(r"\s*\[.*?\]\s*", " ", text).strip()


def held_out():
    ids = {sid for sid, *_ in FACTUAL}
    for name in ("questions.json", "questions_40.json"):
        for q in json.loads((REPO / "experiments" / name).read_text()):
            ids.add(f"{q['episode_id']}:{q['scene_index']}")
    return ids


def turns_of(scene):
    """Group consecutive lines by speaker, dropping empty and stage-direction-only lines."""
    turns = []
    for line in scene:
        text = clean(line["line"])
        if not text:
            continue
        if turns and turns[-1]["speaker"] == line["speaker"]:
            turns[-1]["lines"].append(text)
        else:
            turns.append({"speaker": line["speaker"], "lines": [text]})
    return turns


def to_messages(turns):
    """Dwight turns become assistant messages; neighbouring others merge into one user message."""
    messages = []
    others = []

    def flush():
        if others:
            speakers = {name for name, _ in others}
            if len(speakers) == 1:
                content = " ".join(text for _, text in others)
            else:
                content = "\n".join(f"{name}: {text}" for name, text in others)
            messages.append({"role": "user", "content": content})
            others.clear()

    for turn in turns:
        text = " ".join(turn["lines"])
        if turn["speaker"] == "Dwight":
            flush()
            if messages:
                messages.append({"role": "assistant", "content": text})
        else:
            others.append((turn["speaker"], text))
    flush()
    return messages


def windows(messages):
    """Cut a scene into non-overlapping chats of up to MAX_EXCHANGES user/assistant pairs."""
    # Keep strict user/assistant alternation starting with the user.
    pairs, i = [], 0
    while i + 1 < len(messages):
        if messages[i]["role"] == "user" and messages[i + 1]["role"] == "assistant":
            pairs.append((messages[i], messages[i + 1]))
            i += 2
        else:
            i += 1
    for start in range(0, len(pairs), MAX_EXCHANGES):
        chunk = pairs[start:start + MAX_EXCHANGES]
        if len(chunk) >= MIN_EXCHANGES:
            yield [m for pair in chunk for m in pair]


def main():
    episodes = json.loads((REPO.parent / "office.json").read_text())
    blocked = held_out()
    examples, skipped = [], Counter()
    for episode in episodes:
        for index, scene in enumerate(episode["scenes"]):
            scene_id = f"{episode['id']}:{index}"
            if scene_id in blocked:
                skipped["held out"] += 1
                continue
            for chat in windows(to_messages(turns_of(scene))):
                if sum(len(m["content"]) for m in chat) > MAX_CHARS:
                    skipped["too long"] += 1
                    continue
                if max(len(m["content"]) for m in chat if m["role"] == "assistant") < 25:
                    skipped["only one-word replies"] += 1
                    continue
                examples.append({
                    "conversations": chat,
                    "type": "chat",
                    "metadata": {"episode_id": episode["id"], "scene_id": scene_id},
                })
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(examples, indent=1, ensure_ascii=False))
    sizes = Counter(len(e["conversations"]) // 2 for e in examples)
    print(f"{len(examples)} chats written to {OUTPUT}")
    print("exchanges per chat:", dict(sorted(sizes.items())))
    print("skipped:", dict(skipped))


if __name__ == "__main__":
    main()
