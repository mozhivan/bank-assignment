# 12: T-023 Hybrid retriever

**Task:** T-023 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-023-hybrid-retriever)

**Delivers:** FR-004, FR-022 (retrieval), FR-025

**Blocked by:** 11 (T-022)

**Status:** ready-for-agent

## What to build

- `retrieval/hybrid.py`: filters in SQL (effective, allowed access level, not quarantined), full-text search top 20, vector search top 20, reciprocal rank fusion (k = 60) down to the top 5. It reports the best cosine similarity and the number of passages excluded for each reason.

## Acceptance criteria

- [ ] Unit tests confirm that fusion orders results correctly, a query about overdraft limits returns only v2 passages, an RM never gets RD-10 passages, and a Team Lead can.
