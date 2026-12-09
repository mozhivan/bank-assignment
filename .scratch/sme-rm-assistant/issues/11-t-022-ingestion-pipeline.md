# 11: T-022 Ingestion pipeline

**Task:** T-022 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-022-ingestion-pipeline)

**Delivers:** FR-080, FR-081, FR-082, FR-083, FR-084

**Blocked by:** 10 (T-021), 03 (T-004), 04 (T-005)

**Status:** ready-for-agent

## What to build

- `ingestion/` stages 1–8 (plan §5.10), `jobs/ingest.py` with `--if-empty`, ingestion-run and per-item records, and `make ingest`.
- New versions supersede old ones, the planted RD-12 line is quarantined, and a document that fails to parse is recorded and skipped.

## Acceptance criteria

- [ ] Ingesting from empty gives 12 documents (RD-01 Superseded) with passages and embeddings.
- [ ] A second run reports "12 unchanged".
- [ ] Editing one file re-ingests only that file.
- [ ] A corrupt test file is recorded as failed while the others still succeed.
- [ ] RD-12's planted line is quarantined.
