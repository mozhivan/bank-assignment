"""T-023: reciprocal rank fusion (plan §5.4)."""

from __future__ import annotations

import pytest

from app.retrieval.rrf import reciprocal_rank_fusion


def test_FR_022_fusion_orders_by_summed_reciprocal_ranks():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["c", "a", "d"]], k=60)
    assert [item for item, _ in fused] == ["a", "c", "b", "d"]
    scores = dict(fused)
    assert scores["a"] == pytest.approx(1 / 61 + 1 / 62)
    assert scores["c"] == pytest.approx(1 / 63 + 1 / 61)
    assert scores["d"] == pytest.approx(1 / 63)


def test_FR_022_an_item_in_both_lists_beats_a_single_first_place():
    fused = reciprocal_rank_fusion([["solo", "both"], ["x", "both"]])
    assert fused[0][0] == "both"


def test_FR_022_ties_are_broken_deterministically():
    # Same score (one first place each): the better single rank ties too, so list order decides.
    assert [i for i, _ in reciprocal_rank_fusion([["a"], ["b"]])] == ["a", "b"]
    assert [i for i, _ in reciprocal_rank_fusion([["b"], ["a"]])] == ["b", "a"]
    assert reciprocal_rank_fusion([[], []]) == []
