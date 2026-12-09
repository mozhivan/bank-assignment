# 17: T-034 Mock chat client

**Task:** T-034 · **Track:** track-c · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-034-mock-chat-client)

**Delivers:** FR-120, FR-121, FR-122, FR-123

**Blocked by:** 02 (T-003), 15 (T-032)

**Status:** ready-for-agent

## What to build

- `llm/mock_client.py`, built from the spike: routing by `task` tag, streaming with configurable delays, emitting tool calls, and mock-labelled spans. `llm/factory.py` reads `LLM_PROVIDER`, and the `FOUNDRY_*` settings are documented but unused.
- The mock's output always passes through the guardrails.

## Acceptance criteria

- [ ] An agent using the mock streams, calls a tool and returns schema-valid output, and the trace shows "MODEL (MOCK)".
