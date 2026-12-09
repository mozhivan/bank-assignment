# 04: T-005 Migrations, roles and the insert-only audit table

**Task:** T-005 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-005-migrations-roles-and-the-insert-only-audit-table)

**Delivers:** FR-061 (storage), NFR-005

**Blocked by:** 03 (T-004)

**Status:** ready-for-agent

## What to build

- One Alembic environment per database, with the initial migrations for every table in plan §6.
- Grants for `app_rw`. A trigger and revoked privileges make `audit_events` insert-only.
- `jobs/migrate.py`, which applies only pending migrations.

## Acceptance criteria

- [ ] Migrations run on empty and up-to-date databases without error, and `UPDATE audit_events` as `app_rw` fails.
