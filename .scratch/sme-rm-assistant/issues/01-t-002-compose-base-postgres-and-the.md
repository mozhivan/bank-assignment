# 01: T-002 Compose base: Postgres and the telemetry dashboard

**Task:** T-002 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-002-compose-base-postgres-and-the-telemetry-dashboard)

**Delivers:** FR-140 (partial), NFR-005, C-4

**Blocked by:** None (can start immediately); already done: T-001

**Status:** ready-for-agent

## What to build

- `docker-compose.yml` with the `app` profile: `postgres` (`pgvector/pgvector:pg16`, named volume, health check) and `aspire-dashboard`.
- `prototype/infra/postgres/init/01-databases.sql` creates `crm`, `core_banking`, `knowledge`, `assistant` and their `*_test` twins, the `vector` extension, and the roles `app_rw` and `job_admin`.

## Acceptance criteria

- [ ] `make up` starts both services, `psql` lists all 8 databases with `vector` installed, and the dashboard opens at `:18888`.
