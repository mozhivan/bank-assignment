# 08: T-011 Seed, refresh, reset and bootstrap jobs

**Task:** T-011 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-011-seed-refresh-reset-and-bootstrap-jobs)

**Delivers:** FR-102, FR-104, FR-105, FR-140, FR-141, AS-8.1, AS-8.1a, AS-8.2, AS-8.2a, AS-8.2b

**Blocked by:** 07 (T-010), 10 (T-021), 11 (T-022). The last two were added in run 2: bootstrap and reset run document generation and ingestion.

**Status:** ready-for-agent

## What to build

- `jobs/seed.py`: does nothing when `seed_state` exists.
- `jobs/refresh.py`: re-seeds `crm` and `core_banking` from today, clears `digest_cache` and updates the marker. Knowledge and history are kept.
- `jobs/reset.py`: drops and recreates all four databases, then migrates, seeds and ingests.
- `jobs/bootstrap.py`: generate documents if missing → migrate → seed → `ingest --if-empty` → print the stale warning if the seed is older than `SEED_STALE_DAYS`.
- Compose: the `bootstrap` service with `backend` depending on its successful completion, plus the job services. Wire up `make up`, `make refresh` and `make reset`.

## Acceptance criteria

- [ ] The first `make up` seeds and ingests, and the second prints "skipped" for both with unchanged row counts.
- [ ] `make refresh` changes dates but keeps the IDs and the Drafts.
- [ ] `make reset` restores the starting state.
- [ ] Changing the seed day to 8 days ago prints the warning.
