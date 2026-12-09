# 33: T-061 Calibrate the relevance threshold

**Task:** T-061 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-061-calibrate-the-relevance-threshold)

**Delivers:** FR-024, FR-053, SC-004

**Blocked by:** 32 (T-060)

**Status:** done

## What to build

- Use the eval results to set `QA_MIN_SIMILARITY` so that PQ-12 is refused and every answerable item is answered. Log the chosen value and the margin as a CHOICE.

## Acceptance criteria

- [x] SC-004 passes with the chosen threshold. (`QA_MIN_SIMILARITY=0.475`: `make eval` passes, 42 runs; `test_SC_004_FR_024_FR_053_the_eval_meets_sc_004_at_the_default_relevance_threshold`)
