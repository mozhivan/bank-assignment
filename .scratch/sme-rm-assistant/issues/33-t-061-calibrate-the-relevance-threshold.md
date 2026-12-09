# 33: T-061 Calibrate the relevance threshold

**Task:** T-061 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-061-calibrate-the-relevance-threshold)

**Delivers:** FR-024, FR-053, SC-004

**Blocked by:** 32 (T-060)

**Status:** ready-for-agent

## What to build

- Use the eval results to set `QA_MIN_SIMILARITY` so that PQ-12 is refused and every answerable item is answered. Log the chosen value and the margin as a CHOICE.

## Acceptance criteria

- [ ] SC-004 passes with the chosen threshold.
