# 20: T-042 Policy & Product Q&A

**Task:** T-042 · **Track:** track-d · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-042-p-policy--product-qa)

**Delivers:** FR-020, FR-021, FR-022, FR-023, FR-024, FR-026, FR-027, AS-3.1 to AS-3.8, SC-003

**Blocked by:** 12 (T-023), 16 (T-033), 17 (T-034)

**Status:** ready-for-agent

## What to build

- The question catalogue and PQ-01 to PQ-14 scripts (for RM and Team Lead), a Q&A agent with the `search_reference_documents` tool, `GET /qa/questions`, `POST /qa/ask` (SSE) and `GET /qa/passages/{id}`.
- A consistency test: every scripted quote appears in its RD content and can be retrieved.

## Acceptance criteria

- [ ] All 14 questions behave as spec §8 describes for both roles, including the refusal, the injection block, the version filter and the role filter.
