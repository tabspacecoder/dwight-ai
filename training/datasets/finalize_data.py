"""Regenerate the dialogue data, drop held-out scenes, and check for leakage across all training files.

    python3 training/datasets/finalize_data.py
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent
REPO = TRAINING.parent
ROOT = REPO.parent  # the project root, above the dwight-ai repo: office.json, dwight-extract.py
DATA = TRAINING / "data"
sys.path.insert(0, str(HERE))
from final_test_items import FACTUAL  # noqa: E402


def held_out():
    ids = {sid for sid, *_ in FACTUAL}
    for name in ("questions.json", "questions_40.json"):
        ids |= {f"{q['episode_id']}:{q['scene_index']}" for q in json.loads((REPO / "experiments" / name).read_text())}
    return ids


def main():
    blocked = held_out()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "office.json").symlink_to(ROOT / "office.json")
        subprocess.run([sys.executable, "-B", str(ROOT / "dwight-extract.py")], cwd=tmp, check=True, capture_output=True)
        dialogue = json.loads((Path(tmp) / "dwight_finetuning.json").read_text())

    kept = [d for d in dialogue if f"{d['metadata']['episode_id']}:{d['metadata']['scene_index']}" not in blocked]
    (DATA / "dwight_finetuning.json").write_text(json.dumps(kept, indent=2, ensure_ascii=False))
    print(f"dialogue: {len(dialogue)} extracted, {len(dialogue) - len(kept)} removed from held-out scenes, {len(kept)} kept")

    chats = json.loads((DATA / "chats.json").read_text())
    scene_qa = json.loads((DATA / "scene_qa.json").read_text())
    followups = json.loads((DATA / "followups.json").read_text())
    leaks = [s for s in (
        [f"{d['metadata']['episode_id']}:{d['metadata']['scene_index']}" for d in kept]
        + [c["metadata"]["scene_id"] for c in chats]
        + [s["metadata"]["scene_id"] for s in scene_qa]
        + [f["metadata"]["scene_id"] for f in followups]) if s in blocked]
    print("held-out scenes found in training sources:", len(leaks))

    # Distractor scenes inside scene questions must not be held out either.
    text = "\n".join(s["input"] for s in scene_qa) + "\n".join(f["conversations"][0]["content"] for f in followups)
    episodes = {e["id"]: e for e in json.loads((ROOT / "office.json").read_text())}
    exposed = 0
    for sid in blocked:
        e, i = sid.split(":")
        first = re.sub(r"\s+", " ", f"{episodes[e]['scenes'][int(i)][0]['speaker']}: {episodes[e]['scenes'][int(i)][0]['line']}").strip()
        if len(first) > 40 and first in re.sub(r"\s+", " ", text):
            exposed += 1
    print("held-out scenes appearing as distractors:", exposed)
    print(f"totals -> dialogue {len(kept)}, chats {len(chats)}, scene questions {len(scene_qa)} (x3 when training), follow-ups {len(followups)} (x2)")


if __name__ == "__main__":
    main()
