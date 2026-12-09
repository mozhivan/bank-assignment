# 22: T-044 Follow-up workflow, Drafts, approval and outbox

**Task:** T-044 · **Track:** track-d · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-044-follow-up-workflow-drafts-approval-and-outbox)

**Delivers:** FR-030, FR-036, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, AS-4.4, AS-4.5, AS-4.6, AS-4.8, SC-006

**Blocked by:** 21 (T-043), 14 (T-031)

**Status:** ready-for-agent

## What to build

- MAF workflow: `GuardInput` → `Extract` → `Normalise` → `AwaitDecision` (human-in-the-loop, Postgres checkpoint) → `Commit` or `Discard`.
- `drafts` and `draft_edits`, `/followup`, `/drafts`, approve and reject, and `/outbox`.
- `CrmAdapter.commit_followup`: one transaction, exactly once per `batch_id`, with a startup reconciler for half-done batches.

## Acceptance criteria

- [ ] The US-4 acceptance tests pass.
- [ ] Restarting the backend while Drafts are pending leaves them resumable.
- [ ] The SC-006 test, which tries every route that writes, finds no way to write to CRM or the outbox without the owner's approval.
- [ ] A Team Lead gets 403 on approve and reject.
