# Phase 05: Prototype build

**Goal:** build the prototype task by task from [`specs/tasks.md`](../specs/tasks.md) (Tracks A–F, T-001 to T-066).
**Outputs:** `prototype/`, `scripts/`, `docker-compose.yml`, root `Makefile` and `package.json`
**Status:** In progress. T-001 done (2026-12-09).

**Summary:** Foundations first (T-001 to T-007), with the Microsoft Agent Framework spike (T-003) before any feature code.

---

### 2026-12-09 · RESEARCH · WSL has no Linux distribution on this machine
**By:** Claude · **Refs:** T-001, plan R-5

`wsl -l -v` lists only `docker-desktop`, Docker's internal distribution, which has no Python. So `make help` couldn't be run in WSL itself. It was run instead in a `python:3.12-alpine` container with `make` installed and the repository mounted read-only, which is the same Linux `make` and `python3` that WSL would use. To run `make` from WSL, install a distribution once: `wsl --install -d Ubuntu`, then `sudo apt install make python3`.

### 2026-12-09 · CHOICE · Commands call Docker Compose now and fail clearly until their pieces exist
**By:** Claude · **Refs:** `scripts/dev.py`, FR-141

Every command already builds its real `docker compose` call from plan §9.2. Until `docker-compose.yml` exists (T-002), commands that need it stop with exit code 2 and name the task that adds it. `timings` does the same until T-063. A `--dry-run` flag (or `DEV_DRY_RUN=1`) prints the commands without running them. The job for `docs` is named `docs`, in the `seed` profile; plan §9.1 didn't name it.

### 2026-12-09 · CHOICE · pnpm 12.28.0 pinned; its lockfile pins pnpm itself
**By:** Claude · **Refs:** `package.json`, plan R-8

`packageManager` is `pnpm@12.28.0`, the latest at the time. The root package has no dependencies, but pnpm 12 still writes `pnpm-lock.yaml`, which pins the pnpm binary with integrity hashes. It's committed. Verified with `corepack pnpm run help`, which doesn't need `corepack enable`.

### 2026-12-09 · MILESTONE · T-001 done: scaffold and command runner
**By:** Claude · **Refs:** T-001

Added `scripts/dev.py`, `scripts/dev.mjs`, `Makefile`, `package.json`, `.editorconfig`, `.env.example`, a README stub, and explicit LF rules in `.gitattributes`. `python scripts/dev.py help`, `pnpm run help` and `make help` print the same list; the only difference is Windows line endings. Exit codes pass through every wrapper: unknown command 2, missing compose file 2.

### 2026-12-09 · DECISION · Remaining tasks run as one ticket loop, not one session per task
**By:** User · **Refs:** [`.claude/skills/implement-spec`](../.claude/skills/implement-spec/SKILL.md), [`specs/tasks.md`](../specs/tasks.md)

The user asked not to start each task by hand. Four skills from `mattpocock/skills` were installed with `npx skills add --copy` so they can be adapted for this repo: `implement-spec` (the loop over the ticket graph), `implement` (one ticket), `tdd` and `to-tickets`. The repository has no Ralph-style bash loop; `implement-spec` is its loop.
