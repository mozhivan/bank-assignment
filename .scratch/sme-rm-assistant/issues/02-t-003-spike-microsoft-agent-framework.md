# 02: T-003 Spike: Microsoft Agent Framework

**Task:** T-003 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-003-spike-microsoft-agent-framework)

**Delivers:** R-1, and confirms FR-036 and FR-120 can be built

**Blocked by:** 01 (T-002)

**Status:** ready-for-agent

**Timebox:** half a day

## What to build

- In `prototype/backend/spikes/maf_spike.py`, build a minimal custom **mock chat client** that:
  1. answers with streaming
  2. emits a function call that an agent tool executes
  3. runs inside a two-step **workflow** with a **human-in-the-loop pause**
  4. saves the paused workflow to Postgres through a custom **checkpoint storage**, survives a process restart, and resumes
  5. emits OpenTelemetry spans that show up in the Aspire Dashboard
- Pin the MAF package versions, and record the real class and function names in `logs/05-prototype-build.md`.

## Acceptance criteria

- [ ] All five behaviours work, or the fallback in plan R-1 is chosen and logged as a DECISION, with the user told.

## Human checks

**Blocking only if the spike fails.** If any of the five behaviours can't be made to work within the timebox, choosing the plan R-1 fallback is the user's DECISION. Commit the spike as it stands, set `Status: ready-for-human`, and put the question under `## Comments`.
