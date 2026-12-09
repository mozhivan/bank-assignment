# 03: T-004 Backend skeleton

**Task:** T-004 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-004-backend-skeleton)

**Delivers:** NFR-001, NFR-006 (base), C-3

**Blocked by:** 01 (T-002), 02 (T-003)

**Status:** ready-for-agent

## What to build

- uv project (`pyproject.toml`, `uv.lock`).
- `app/main.py`, `config.py` (pydantic-settings), one async engine per database, `GET /api/health`, OpenTelemetry setup, and the standard error shape.
- Multi-stage Dockerfile: `base`, `models` (downloads the fastembed model), `runtime` and `test`.
- Add the `backend` service to Compose.

## Acceptance criteria

- [ ] `/api/health` reports all four databases OK, a request appears as a trace in the Aspire Dashboard, and the image runs with networking disabled.
