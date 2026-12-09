"""Relevance threshold (FR-024, FR-053, plan §5.4): when no retrieved passage scores above the
threshold, nothing is generated and the answer is "not found in CBD policy". The score is the best
cosine similarity among the fused top passages, which means the same across queries."""

from __future__ import annotations

from app.guardrails.result import GuardResult


class RelevanceThreshold:
    name = "relevance_threshold"

    def __init__(self, min_similarity: float) -> None:
        self.min_similarity = min_similarity

    def check(self, best_similarity: float) -> GuardResult:
        relevant = best_similarity > self.min_similarity
        return GuardResult(
            self.name,
            passed=relevant,
            blocked=not relevant,
            detail={"best_similarity": round(best_similarity, 3), "threshold": self.min_similarity},
        )
