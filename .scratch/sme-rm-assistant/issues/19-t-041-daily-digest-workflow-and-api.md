# 19: T-041 Daily Digest workflow and API

**Task:** T-041 · **Track:** track-d · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-041-daily-digest-workflow-and-api)

**Delivers:** FR-014, FR-015, FR-016, AS-1.4, AS-2.1, AS-2.2, AS-2.4, AS-2.5, AS-2.6, SC-002

**Blocked by:** 18 (T-040), 17 (T-034)

**Status:** ready-for-agent

## What to build

- MAF workflow: `DetectAlerts` → `WriteReasons` (agent with narrative templates). Alerts pass through unchanged. `digest_cache`. `GET /digest?rm_id=` with the Team Lead check.

## Acceptance criteria

- [ ] The US-2 acceptance tests pass, and changing the mock's narrative output can't change the Alerts or their order (an AS-2.4 test with a mock that tries to).
