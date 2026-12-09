# 16: T-033 Guardrails

**Task:** T-033 · **Track:** track-c · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-033-guardrails)

**Delivers:** FR-050, FR-051, FR-052, FR-053, FR-054, FR-055

**Blocked by:** 15 (T-032)

**Status:** ready-for-agent

## What to build

- `guardrails/`: `PiiMasker` (Emirates ID, IBAN, UAE phone, email, with typed placeholders and restoring values), `InjectionScreen`, `CitationVerifier`, `RelevanceThreshold`, `SchemaValidator`, `AccessGuard`, and a pipeline that records results in the trace and audits blocks. Also the structured-output schemas from plan §5.13.

## Acceptance criteria

- [ ] Unit tests catch each pattern, let harmless phrases through, and block correctly.
- [ ] Every guardrail shows a pass or fail step in a trace.
