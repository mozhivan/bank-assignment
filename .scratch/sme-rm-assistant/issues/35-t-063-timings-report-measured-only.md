# 35: T-063 Timings report (measured only)

**Task:** T-063 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-063-timings-report-measured-only)

**Delivers:** NFR-003, NFR-004

**Blocked by:** 34 (T-062)

**Status:** done

## What to build

- `make timings`: cold and warm `up`, and p50 and p95 for the Digest, the Q&A first token and Follow-up Drafts. Results are printed against the targets.

## Acceptance criteria

- [x] The numbers are recorded in `logs/05-prototype-build.md`, with any miss logged as a PROBLEM. (two misses: Q&A first token and Follow-up Drafts)
- [x] No tuning is done. (no application code changed in T-063)
