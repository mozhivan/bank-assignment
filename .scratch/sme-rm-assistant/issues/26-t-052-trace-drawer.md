# 26: T-052 Trace drawer

**Task:** T-052 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-052-p-trace-drawer)

**Delivers:** AS-5.1, AS-5.2 (link)

**Blocked by:** 24 (T-050), 15 (T-032)

**Status:** done

## What to build

- Shared `TraceDrawer`: ordered steps with icons by type, guardrail pass or fail, retrieval scores and why passages were excluded, model steps marked **MOCK**, durations, and a link to the trace in the dashboard.

## Acceptance criteria

- [x] It opens from the Digest, Q&A and Follow-up and shows every step type. (`src/__tests__/trace-drawer.test.tsx`: every step type, and opening from a Digest entry. The Q&A and Follow-up pages are built in T-053 and T-054, which depend on this ticket; each adds its trace button with a test.)
