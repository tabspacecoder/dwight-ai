import json
from pathlib import Path

from django.core.management.base import BaseCommand

from chat import evaluation, rag

EVAL_QUESTIONS = Path(__file__).resolve().parents[2] / "eval_questions.json"


class Command(BaseCommand):
    help = (
        "Score scene search on the held-out questions (chat/eval_questions.json): how often the "
        "right scene is first, in the top 3 and in the top 10. Needs the embedding model in LM Studio."
    )

    def add_arguments(self, parser):
        parser.add_argument("--fail-below", type=float, default=None,
                            help="Exit with an error if hit@3 is below this fraction (for CI).")

    def handle(self, *args, **options):
        factual = json.loads(EVAL_QUESTIONS.read_text())

        index = rag.load_index()
        ranks, misses = [], []
        for item in factual:
            scene_id, question = item["scene_id"], item["question"]
            vector = rag.embed([rag.QUERY_PREFIX + question])[0]
            found = index.search(question, vector, limit=10)
            rank = evaluation.rank_of(scene_id, found)
            ranks.append(rank)
            if rank is None or rank > 3:
                misses.append((question, scene_id, rank))

        result = evaluation.summarize(ranks)
        self.stdout.write(
            f"{result['total']} questions: hit@1 {result['hit@1']:.0%}, hit@3 {result['hit@3']:.0%}, "
            f"hit@10 {result['hit@10']:.0%}, MRR {result['mrr']:.2f}"
        )
        for question, scene_id, rank in misses:
            self.stdout.write(f"  outside top 3 (rank {rank or '>10'}): {question} [{scene_id}]")
        threshold = options["fail_below"]
        if threshold is not None and result["hit@3"] < threshold:
            raise SystemExit(f"hit@3 {result['hit@3']:.2f} is below {threshold}")
