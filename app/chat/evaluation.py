"""Retrieval metrics for the held-out questions, so a change to search can be measured."""


def summarize(ranks, cutoffs=(1, 3, 10)):
    """ranks: for each question, the 1-based position of the right scene, or None if missing.

    Returns hit rates at each cutoff and the mean reciprocal rank.
    """
    total = len(ranks)
    if not total:
        return {"total": 0, "mrr": 0.0, **{f"hit@{k}": 0.0 for k in cutoffs}}
    result = {"total": total}
    for k in cutoffs:
        result[f"hit@{k}"] = sum(1 for r in ranks if r is not None and r <= k) / total
    result["mrr"] = sum(1 / r for r in ranks if r) / total
    return result


def rank_of(target, ranked_ids):
    try:
        return ranked_ids.index(target) + 1
    except ValueError:
        return None
