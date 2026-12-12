"""Print fresh candidate scenes for a hand-writing batch: python3 training/datasets/sample_scenes.py N"""
import glob, importlib.util, json, random, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from final_test_items import FACTUAL

batch = int(sys.argv[1])
episodes = json.loads((REPO.parent / "office.json").read_text())
used = {sid for sid, *_ in FACTUAL}
for name in ("questions.json", "questions_40.json"):
    used |= {f"{q['episode_id']}:{q['scene_index']}" for q in json.loads((REPO / "experiments" / name).read_text())}
for path in glob.glob(str(HERE / "*_items*.py")):
    if "final_test" in path:
        continue
    spec = importlib.util.spec_from_file_location("m", path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    used |= {a[0] for a in getattr(mod, "ANSWERABLE", [])}
pool = []
for e in episodes:
    for i, scene in enumerate(e["scenes"]):
        if f"{e['id']}:{i}" in used:
            continue
        lines = [f"{l['speaker']}: {re.sub(r'\s*\[.*?\]\s*', ' ', l['line']).strip()}" for l in scene]
        text = " / ".join(lines)
        if 110 <= len(text) <= 330 and re.search(
            r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|hundred|thousand|million)\b|"
            r"\b(favorite|my (name|dad|mom|mother|father|sister|brother|wife|dog|cat|car|farm|job)|called|named|bought|sold|hate|love|afraid|"
            r"born|lives|works|moved|fired|hired|promoted|quit|won|lost|invented|dream|plan|secret|rule|because)\b", text, re.I):
            pool.append((f"{e['id']}:{i}", text))
random.Random(1000 + batch).shuffle(pool)
for sid, text in pool[:int(sys.argv[2]) if len(sys.argv) > 2 else 150]:
    print(f"{sid} | {text}")
