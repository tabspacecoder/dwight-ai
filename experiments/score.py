"""Hand grades made blind: letters judged wrong or unanswered for each item."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
WRONG = {
    "given": {5: "A", 11: "AB", 14: "ABC", 15: "B", 18: "B", 26: "C", 31: "A", 33: "A", 36: "C", 37: "A", 40: "C"},
    "search": {1: "A", 6: "AB", 7: "C", 8: "B", 9: "AB", 14: "ABC", 15: "B", 18: "B", 19: "C", 20: "C",
               24: "C", 26: "A", 31: "ABC", 35: "AB", 36: "ABC", 40: "C"},
}
key = json.loads((HERE / "grading_key.json").read_text())
for condition, wrong in WRONG.items():
    score = Counter()
    for q in range(1, 41):
        for letter, model in zip("ABC", key[f"{condition}:{q}"]):
            score[model] += letter not in wrong.get(q, "")
    print(condition, dict(score))
