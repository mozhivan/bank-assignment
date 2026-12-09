# 15: T-032 Trace recorder, audit writer and trace API

**Task:** T-032 · **Track:** track-c · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-032-trace-recorder-audit-writer-and-trace-api)

**Delivers:** FR-060, FR-061, FR-062, NFR-006

**Blocked by:** 03 (T-004), 04 (T-005)

**Status:** ready-for-agent

## What to build

- A per-request `TraceRecorder` in a context variable, saved to `assistant.traces`. The OpenTelemetry trace ID is used as the trace ID. An audit writer, and `GET /traces/{id}` with access checks.

## Acceptance criteria

- [ ] A test request produces a saved trace, an audit row and a dashboard trace that all share one ID.
