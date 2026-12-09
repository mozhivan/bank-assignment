# 18: T-040 Alert rules and scoring

**Task:** T-040 · **Track:** track-d · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-040-p-alert-rules-and-scoring)

**Delivers:** FR-010, FR-011, FR-012, FR-013, NFR-002, spec §6

**Blocked by:** 14 (T-031)

**Status:** ready-for-agent

## What to build

- `alerts/rules.yaml`, one pure rule per Alert Type, and `scoring.py` with the tie-breaks.

## Acceptance criteria

- [ ] Unit tests with hand-worked cases cover every severity band, the urgency factor, the exposure factor and the tie-break order.
- [ ] AS-2.3 passes on seeded data.
