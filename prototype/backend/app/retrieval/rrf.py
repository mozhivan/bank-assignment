"""Reciprocal rank fusion (plan §5.4): each list adds 1 / (k + rank) for every item it ranks,
ranks counted from 1. Scores can't be compared across queries, only within one."""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from typing import TypeVar

K = 60

T = TypeVar("T", bound=Hashable)


def reciprocal_rank_fusion(rankings: Sequence[Sequence[T]], k: int = K) -> list[tuple[T, float]]:
    scores: dict[T, float] = {}
    best_rank: dict[T, int] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
            best_rank[item] = min(best_rank.get(item, rank), rank)
    # Ties go to the item with the better single rank, then to the earlier list's order.
    order = {item: n for n, item in enumerate(dict.fromkeys(i for r in rankings for i in r))}
    return sorted(scores.items(), key=lambda pair: (-pair[1], best_rank[pair[0]], order[pair[0]]))
