"""Ranking metrics for offline evaluation (Precision@k and NDCG@k)."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


def precision_at_k(ranked_ids: Sequence[str], relevant_ids: set[str] | Sequence[str], k: int = 3) -> float:
    """Share of the top-k results that are relevant (divides by k)."""
    if k <= 0:
        raise ValueError("k must be positive")
    relevant = set(relevant_ids)
    return sum(1 for pid in ranked_ids[:k] if pid in relevant) / k


def ndcg_at_k(ranked_ids: Sequence[str], gains: Mapping[str, float], k: int = 3) -> float:
    """NDCG@k with graded relevance ``gains`` (missing id = 0). 0 if nothing is relevant."""
    if k <= 0:
        raise ValueError("k must be positive")
    dcg = sum(gains.get(pid, 0.0) / math.log2(i + 2) for i, pid in enumerate(ranked_ids[:k]))
    ideal = sorted((g for g in gains.values() if g > 0), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0
