# Phase 05: Prototype build

**Goal:** build the prototype task by task from [`specs/tasks.md`](../specs/tasks.md) (Tracks A–F, T-001 to T-066).
**Outputs:** `prototype/`, `scripts/`, `docker-compose.yml`, root `Makefile` and `package.json`
**Status:** Done 2026-12-10, every prototype and change ticket closed; the final check continues in phase 06. T-001 to T-007 done (2026-12-09): Track A, the foundations, is complete; the MAF spike passed, so no R-1 fallback. T-010, T-011 and T-020 to T-023 done (2026-12-09): Track B, data and knowledge, is complete and reviewed. T-030 to T-034 done (2026-12-09): Track C, the shared platform, is complete and reviewed. T-040 to T-045 done (2026-12-09): Track D, the use cases' backend, is complete and reviewed. Run 6 (Track F, tickets 32–38) done, T-066 verified by the user (2026-12-10). Change and bug tickets 40 to 47 done.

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

### 2026-12-09 · CHOICE · The ticket loop runs one ticket at a time in the main checkout
**By:** Claude · **Refs:** [`implement-spec`](../.claude/skills/implement-spec/SKILL.md)

Upstream `implement-spec` starts implementers in parallel worktrees and merges them with a merger subagent. Here every ticket from T-002 on starts Docker Compose with fixed host ports, the gitignored `.env` exists only in the main checkout, and the history is meant to have one commit per task. So implementers run one at a time on the integration branch, in ticket-number order. Alternative considered: parallel worktrees, each with its own Compose project and ports. Rejected because the configuration cost and port clashes outweigh the time saved on a single laptop.

### 2026-12-09 · CHOICE · Each run pushes an integration branch and opens a draft PR; the user merges
**By:** Claude · **Refs:** [`implement-spec`](../.claude/skills/implement-spec/SKILL.md), [`docs/agents/commits.md`](../docs/agents/commits.md)

A run works on `impl/<selection>`, pushes after every ticket and opens a draft PR into `main`. It ends with a `review-mp` review, a fix commit if needed, and the PR marked ready. The user merges with "Rebase and merge", which keeps one commit per task on `main`. Starting the skill counts as asking for its commits and pushes. Alternative considered: committing straight to `main`. Rejected because there would be no point at which the user reviews the work.

### 2026-12-09 · CHOICE · Human checkpoints park a ticket instead of stopping the loop
**By:** Claude · **Refs:** [`implement-spec`](../.claude/skills/implement-spec/SKILL.md), [`implement`](../.claude/skills/implement/SKILL.md)

A ticket that needs a person is set to `Status: ready-for-human`, with its question under `## Comments`, and the loop carries on with the rest of the frontier. A ticket that fails twice is parked the same way, and three parked tickets stop the run. Checks that don't need to block, such as the user's sample review of T-020 and the Chrome dictation check in T-054, are logged as OPEN, and the ticket closes.

### 2026-12-09 · CHOICE · Test seams come from plan §11; the final review uses review-mp
**By:** Claude · **Refs:** [`tdd`](../.claude/skills/tdd/SKILL.md), [`specs/plan.md` §11](../specs/plan.md)

Upstream `tdd` asks the user to confirm test seams before each test, which would stall an unattended loop. Plan §11 already agrees them (API acceptance tests named by spec ID, the listed unit tests, Vitest components), so `tdd` uses those and logs any new seam as a CHOICE. Upstream skills call `code-review`, which in Claude Code runs the built-in review, not this repo's `review-mp`. The calls now name `review-mp`. Inside the loop, `implement` skips its own review, because a subagent can't start reviewer subagents; `implement-spec` reviews the whole branch once at the end.

### 2026-12-09 · CHOICE · Two human checks in tasks.md no longer block their tickets
**By:** Claude · **Refs:** tickets 09 (T-020), 28 (T-054)

T-020's "the user has looked through a sample" and T-054's Chrome dictation check are logged as OPEN, and the ticket closes, so the loop isn't held up. Everything downstream depends on T-020, and T-066 repeats the dictation check anyway. T-066 itself stays `ready-for-human`, and T-003 parks only if the spike fails.

### 2026-12-09 · MILESTONE · Task breakdown split into 39 tickets and 7 runs
**By:** Claude · **Refs:** [`.scratch/sme-rm-assistant/issues/`](../.scratch/sme-rm-assistant/issues/), [`runs.md`](../.scratch/sme-rm-assistant/runs.md)

Every task that wasn't done is now a ticket file, numbered in dependency order: 01–37 for T-002 to T-065, 38 for T-066 and 39 for P-09. Each keeps its task ID, text and Delivers line word for word, with Deps as `Blocked by:` and Done-when as acceptance checkboxes. A script checked that every blocker has a lower number. `runs.md` lists one `/implement-spec` command per track, plus T-066 by hand.

### 2026-12-09 · DECISION · Prototype runs commit to main; feature requests and bug fixes get a branch
**By:** User · **Refs:** [`implement-spec`](../.claude/skills/implement-spec/SKILL.md), [`runs.md`](../.scratch/sme-rm-assistant/runs.md)

This replaces the earlier CHOICE "Each run pushes an integration branch and opens a draft PR". The prototype is built in parts, straight on `main`: without `--branch`, `/implement-spec` commits to the current branch and pushes it after every ticket, with no PR. The end-of-run `review-mp` reviews from the run's start commit, and its fixes land as follow-up commits. Feature requests and bug fixes become tickets from 40 on, and run with `--branch fix/<slug>` or `--branch feat/<slug>`, which opens a draft PR for the user to merge.

### 2026-12-09 · DECISION · One agent implements each run; subagents only for small lookups
**By:** User · **Refs:** [`implement-spec`](../.claude/skills/implement-spec/SKILL.md), [`implement`](../.claude/skills/implement/SKILL.md)

This replaces how the earlier CHOICEs delegated the work. The session that starts `/implement-spec` gathers the run's context once and implements every ticket itself, following `implement` in place. It also does the end-of-run review itself, on `review-mp`'s Standards and Spec axes, without reviewer subagents. A subagent is allowed only for a lookup or check that finishes fast, reads a few files or pages, changes nothing and answers in about 10 lines. Context stays lean by reading the spec and plan by section and trimming command output. The ticket statuses, `git log` since the run start and this log are the run's state after a compaction.

### 2026-12-09 · CHOICE · pgvector is installed in template1, and job_admin owns the databases
**By:** Claude · **Refs:** T-002, [`01-databases.sql`](../prototype/infra/postgres/init/01-databases.sql), FR-105

Installing `vector` needs a superuser, but `reset` (T-011) recreates the databases as `job_admin`. With the extension in `template1`, every database created from it has `vector` already. `job_admin` has `CREATEDB` and owns all eight databases; `app_rw` gets `CONNECT` on them only, and nobody but the superuser can connect to `postgres`. Role passwords come from the environment through psql's `\getenv`. Alternative considered: a shell init script, rejected because the plan names a `.sql` file and psql 16 can read the environment itself.

### 2026-12-09 · CHOICE · Postgres also runs in the seed and ingest profiles; Compose works without .env
**By:** Claude · **Refs:** T-002, plan §9.1, [`docker-compose.yml`](../docker-compose.yml)

Plan §9.1 lists Postgres under `app`, `test` and `eval` only, but the `seed` and `ingest` jobs need it too. Every variable has a `${VAR:-default}` matching `.env.example`, so a fresh copy starts without a `.env`. The host port is `POSTGRES_HOST_PORT` (default 5432), added to `.env.example`. The health check uses TCP, because during first-time init Postgres listens only on its socket, so the service turns healthy only after the init script has finished.

### 2026-12-09 · CHOICE · Aspire Dashboard pinned to 13.6.5, signed-in access turned off
**By:** Claude · **Refs:** T-002, NFR-006

`mcr.microsoft.com/dotnet/aspire-dashboard:13.6.5` was the latest numbered tag on MCR. `ASPIRE_DASHBOARD_UNSECURED_ALLOW_ANONYMOUS=true` opens it without the login token it prints to its log; fine for a local demo, and noted as such in Compose. OTLP/gRPC is on 18889 (HTTP on 18890, not published).

### 2026-12-09 · MILESTONE · T-002 done: Postgres and the Aspire Dashboard in Compose
**By:** Claude · **Refs:** T-002

`python scripts/dev.py up` starts both. `psql` lists `crm`, `core_banking`, `knowledge`, `assistant` and their `*_test` twins, each with `vector` 1.0.0; `app_rw` can connect to them and is refused on `postgres`. The dashboard opens at `:18888` without a token. `up` still prints "no such service: bootstrap" after starting; that service arrives in T-011.

### 2026-12-09 · RESEARCH · MAF 1.27.0 does all five things the plan needs from it
**By:** Claude · **Refs:** T-003, plan R-1, FR-036, FR-120, [`maf_spike.py`](../prototype/backend/spikes/maf_spike.py), [`docs/research/maf-python-api.md`](../docs/research/maf-python-api.md)

The spike ran with `agent-framework-core` 1.27.0 on Python 3.13 locally and on 3.12 with `uv run` in a container. A mock client streamed its answer, emitted a function call that the `lookup_customer` tool ran, a two-step workflow paused on `ctx.request_info`, the checkpoint went to Postgres, a new process loaded it and finished with approve and with reject, and the dashboard showed `invoke_workflow`, `invoke_agent`, `chat mock-1` and `execute_tool` spans. Real names: `BaseChatClient._inner_get_response` composed with `FunctionInvocationLayer`, `ChatMiddlewareLayer` and `ChatTelemetryLayer`; `Executor`, `@handler`, `@response_handler`, `WorkflowBuilder(start_executor=..., checkpoint_storage=...)`; the `CheckpointStorage` protocol; `workflow.run(checkpoint_id=..., responses=...)`; `configure_otel_providers`. Confidence: high, each was run. Also confirmed: `fastembed` 0.9.1 ships `paraphrase-multilingual-MiniLM-L12-v2` at 384 dimensions (plan §2).

### 2026-12-09 · CHOICE · Pinned versions for the backend
**By:** Claude · **Refs:** T-003, plan §2

`agent-framework-core==1.27.0` (not the `agent-framework` meta-package, which installs about 30 provider packages), `opentelemetry-sdk` and `opentelemetry-exporter-otlp-proto-grpc` 1.46.1, `opentelemetry-instrumentation-logging` 0.67b1 (without it `configure_otel_providers()` fails on SDK 1.46+), `asyncpg` 0.32.0, `fastembed` 0.9.1. They're in the spike's inline script header now and move to `pyproject.toml` in T-004.

### 2026-12-09 · CHOICE · Checkpoints are encoded with MAF's private encoding helpers
**By:** Claude · **Refs:** T-003, FR-036

The Postgres checkpoint store saves `encode_checkpoint_value(checkpoint.to_dict())` as `jsonb`. The helpers are in the private module `agent_framework._workflows._checkpoint_encoding`, which MAF's own `FileCheckpointStorage` uses; 1.27.0 has no public alias. Request and response payloads must be registered with `register_checkpoint_type`, because loading unpickles only allowed types. Alternative considered: storing only our own Draft state and starting a new run on approval (the R-1 fallback). Not needed, since the real checkpoint works; the private import is pinned by the exact version, and T-044's restart test would catch it moving.

### 2026-12-09 · MILESTONE · T-003 done: the MAF spike passed, no fallback needed
**By:** Claude · **Refs:** T-003, plan R-1

All five behaviours work, so FR-036 and FR-120 can be built on MAF as planned. The API notes for T-034, T-041 and T-044 are in [`docs/research/maf-python-api.md`](../docs/research/maf-python-api.md). Run the spike with `uv run spikes/maf_spike.py all` from `prototype/backend` while Compose is up.

### 2026-12-09 · PROBLEM · The T-002 log entries were written in the wrong encoding
**By:** Claude · **Refs:** T-002, T-003

A script appended the T-002 entries with Python's Windows default encoding (cp1252), so their `·` characters weren't UTF-8, and the next edit failed. The T-003 commit therefore went out without these entries. The file was repaired by decoding only the invalid bytes as cp1252, and the entries were added in a follow-up commit. File edits now go through UTF-8-only tools.

### 2026-12-09 · CHOICE · Backend images are built on Debian trixie, with the venv in /opt/venv
**By:** Claude · **Refs:** T-004, plan §9.1, [`Dockerfile`](../prototype/backend/Dockerfile)

uv 0.13.13 no longer publishes `bookworm` images, so `base` is `ghcr.io/astral-sh/uv:0.13.13-python3.12-trixie-slim` and `runtime` is `python:3.12-slim-trixie`, the same Debian and Python. `base` installs only the locked dependencies, `models` downloads the fastembed model into `/models` in its own layer, and `runtime` copies both, runs as a non-root user and sets `HF_HUB_OFFLINE=1`. `test` adds the `dev` group (pytest, pytest-asyncio, httpx) and the tests. `uv.lock` was made with the same uv image, so nothing needs uv on the host. The runtime image is 1.12 GB, most of it onnxruntime and the model.

### 2026-12-09 · CHOICE · The app is built by a factory; settings default to .env.example
**By:** Claude · **Refs:** T-004, [`app/main.py`](../prototype/backend/app/main.py), [`app/config.py`](../prototype/backend/app/config.py)

Uvicorn runs `app.main:create_app --factory`, so importing the app has no side effects and tests can build their own. `Settings` defaults match `.env.example`; Compose passes `.env` only if it exists. `DATABASE_SUFFIX=_test` points all four engines at the test twins (for T-007), and an empty `OTEL_EXPORTER_OTLP_ENDPOINT` turns export off. MAF's `configure_otel_providers` sets up the OpenTelemetry providers, so FastAPI, SQLAlchemy and MAF spans share one exporter.

### 2026-12-09 · CHOICE · /api/health answers 503 "degraded" when a database is down
**By:** Claude · **Refs:** T-004, plan §7

It checks the four databases in parallel with `SELECT 1` as `app_rw` (3 s timeout each) and returns `{status, databases: {name: "ok" | "error: <type>"}}`. Errors from every route use `{error: {code, message, trace_id}}`; an unhandled exception returns `internal_error` with no detail, and the detail goes to the log. Health requests are traced like any other, which gives the dashboard check something to find; Compose has no health check on `backend`, so they don't flood it.

### 2026-12-09 · OPEN · The API docs page loads Swagger UI from a CDN
**By:** Claude · **Refs:** T-004, NFR-001

FastAPI's `/api/docs` pulls Swagger UI's JavaScript and CSS from `cdn.jsdelivr.net`, so with no network the page is blank. The backend itself makes no outbound calls, and the product UI doesn't use this page; it's a developer aid. If the offline demo (T-066) should include it, the assets can be served locally. Left as is for now.

### 2026-12-09 · MILESTONE · T-004 done: backend skeleton
**By:** Claude · **Refs:** T-004

`/api/health` reports `crm`, `core_banking`, `knowledge` and `assistant` OK. The request and its SQLAlchemy queries appear as a trace for `rm-assistant-backend` in the Aspire Dashboard, under the same trace ID the 404 error body returned. With `--network none` the image starts, embeds English and Arabic with the baked-in model (384 dimensions) and answers health with 503 and every database unreachable. The `up` URL for API docs is now `/api/docs`.

### 2026-12-09 · CHOICE · Models per database; initial migrations generated from them, then reviewed
**By:** Claude · **Refs:** T-005, plan §6, [`app/db/models/`](../prototype/backend/app/db/models/), [`migrations/`](../prototype/backend/migrations/)

Each store has its own `DeclarativeBase` in `app/db/models/<db>.py`, so no model can point at another database (NFR-005). Each Alembic environment (`alembic -n <db>`) shares one `migrations/_env.py` and runs as `job_admin`. The `0001_initial` revisions were autogenerated from the models, then edited by hand to add the grants, the audit trigger and the pgvector import. Additions to plan §6: `workflow_checkpoints.workflow_name`, because MAF's `CheckpointStorage` lists checkpoints by workflow name (T-003); `sessions.id` is text, the 256-bit session ID of plan §5.1 rather than a UUID; `draft_edits` and `ingestion_items` get an `id` too; `CHECK` constraints on the enumerated columns; `audit_events.user_id` has no foreign key, because failed sign-ins name users that don't exist. Full-text search uses the `english` configuration, since generated content is in English (FR-111).

### 2026-12-09 · CHOICE · app_rw gets only the grants its routes need
**By:** Claude · **Refs:** T-005, plan §5.7, §5.9, NFR-005

`crm`: `SELECT` on every table, `INSERT` only on `call_reports`, `follow_up_tasks` and `outbox_emails`, which an approved follow-up commits. `core_banking` and `knowledge`: `SELECT` only, since the seed and ingestion jobs write as `job_admin`. `assistant`: `SELECT` on `users` and `seed_state`; full DML on `sessions`, `drafts`, `draft_edits`, `workflow_checkpoints`, `traces` and `digest_cache`; `SELECT, INSERT` on `eval_runs` and `audit_events`. A later migration that adds a table grants its own privileges through `migrations/_grants.py`.

### 2026-12-09 · CHOICE · The audit trigger also stops the owner; only TRUNCATE gets past it
**By:** Claude · **Refs:** T-005, FR-061, plan §5.9

`app_rw` has no `UPDATE`, `DELETE` or `TRUNCATE` on `audit_events`, and a row trigger rejects `UPDATE` and `DELETE` for every role, `job_admin` included. `TRUNCATE`, which fires no row trigger, stays possible for the owner only: the T-007 test fixtures need it to clean the `*_test` databases, and `reset` drops the databases anyway (the exception plan §5.9 allows). Alternative considered: a statement trigger on `TRUNCATE` too, rejected because the fixtures would then have to disable it.

### 2026-12-09 · MILESTONE · T-005 done: migrations, grants and the insert-only audit table
**By:** Claude · **Refs:** T-005

`python -m jobs.migrate` applied `0001` to all four databases, then reported all four up to date on a second run; with `DATABASE_SUFFIX=_test` it did the same for the twins, and `alembic downgrade base` followed by a new migrate worked there. As `app_rw`, `INSERT` into `audit_events` works and `UPDATE`, `DELETE` and `TRUNCATE` are refused; as `job_admin`, `UPDATE` and `DELETE` are refused by the trigger. `app_rw` also can't write to `knowledge` or to `assistant.users`.

### 2026-12-09 · CHOICE · Frontend on the current majors: Vite 8, React 19, TypeScript 7, Tailwind 4
**By:** Claude · **Refs:** T-006, plan §2, §8, [`package.json`](../prototype/frontend/package.json)

Latest stable at build time: Vite 8.4, React 19.3, TypeScript 7.0 (the native compiler, which drops `baseUrl`, so the `@/*` alias is a plain `paths` entry), Tailwind 4.3 through `@tailwindcss/vite`, react-router 8.5, TanStack Query 5, i18next 27 with react-i18next 18, and shadcn/ui components (button, badge, dropdown menu) on `radix-ui`. pnpm 12.28.0 through Corepack, the same pin as the root. Inter and Noto Sans Arabic come from `@fontsource`, so fonts are bundled. The bundle is 528 kB of JavaScript (168 kB gzipped); Vite warns above 500 kB, which is left alone until the real pages exist.

### 2026-12-09 · PROBLEM · The shadcn CLI installed an unrelated npm package named `cn`
**By:** Claude · **Refs:** T-006

`shadcn add` resolved the `utils` alias to the bare module `cn` and added that package from npm, instead of importing `cn` from `@/lib/utils`. The package was removed and the three components now import `@/lib/utils`; `pnpm-lock.yaml` has no trace of it. Later `shadcn add` runs need the same check.

### 2026-12-09 · CHOICE · CBD's logo is downloaded once and committed
**By:** Claude · **Refs:** T-006, NFR-001, NFR-007, [`docs/research/uae-context.md`](../docs/research/uae-context.md)

The SVG from the URL in the brand research is stored at `public/brand/cbd-logo.svg` (5.9 kB). It was checked for scripts and external references first; it has neither. The theme maps CBD teal `#006E7D`, dark teal `#034142` and lime `#C0DF16` onto the shadcn CSS variables. The language choice is kept in `localStorage` under `rm-assistant.language`.

### 2026-12-09 · CHOICE · nginx streams the API unbuffered and lets the backend reject large uploads
**By:** Claude · **Refs:** T-006, plan §8, FR-031, [`nginx.conf`](../prototype/frontend/nginx.conf)

`/api/` is proxied with `proxy_buffering off`, so Q&A tokens over SSE arrive as they're sent, and with `client_max_body_size 1m`, so an upload over 800 KB still reaches the backend and gets its own error message rather than nginx's. Other paths fall back to `index.html` for client-side routes. The Dockerfile's `test` stage runs `pnpm run test`, which T-007 defines.

### 2026-12-09 · CHOICE · The network-tab check was automated with headless Chromium
**By:** Claude · **Refs:** T-006, NFR-001, FR-110

In place of looking at a browser's network tab by hand, a Playwright script (`mcr.microsoft.com/playwright/python:v1.65.3-noble`, on the Compose network) loaded the shell, recorded every request, switched to Arabic and reloaded. It found 21 requests, all to the frontend itself. In Arabic, `<html>` has `lang="ar" dir="rtl"`, the logo and the first navigation item move from x = 16 to the right edge (x ≈ 1150 of 1280), and the choice survives the reload. The check is a one-off; T-066 repeats it by hand.

### 2026-12-09 · MILESTONE · T-006 done: frontend skeleton
**By:** Claude · **Refs:** T-006

`make up` now also builds and starts `frontend`, which serves the shell at `:8080`: CBD logo, the six navigation entries from plan §8 as placeholders, the "Prototype: synthetic data" badge, the language switch, the user-menu placeholder and a link to the telemetry dashboard. `/api` reaches the backend through nginx, and no request leaves the stack.

### 2026-12-09 · CHOICE · The coverage matrix scans test names and runs on the host
**By:** Claude · **Refs:** T-007, FR-130, SC-005, plan §11, [`coverage_matrix.py`](../prototype/backend/tests/coverage_matrix.py)

It reads the IDs **defined** in `spec.md` (list items that start with a bold `AS-`, `FR-`, `NFR-` or `SC-` ID; mentions in running text don't count), and the IDs named by tests: Python `def test_AS_1_1a_...` / `test_FR_024_...`, and Vitest `it`/`test`/`describe` titles such as `"FR-131: ..."`. A requirement is covered when a test names it; whether that test passes is what the suites report. AS-4.1(c) dictation gets its own manual row next to AS-4.1, and AS-8.5 is manual. It uses only the standard library, so `scripts/dev.py test` runs it with the host's Python after both suites, as CI will; `--strict` (exit 1 if anything is missing) is there for T-062. Alternative considered: a pytest plugin, rejected because it can't see the frontend's tests.

### 2026-12-09 · CHOICE · Demo usernames: rm.aisha, rm.omar and tl.layla
**By:** Claude · **Refs:** T-007, spec §3, [`seed/identities.py`](../prototype/backend/seed/identities.py)

The test fixtures need the identities before the seed job (T-010) exists, so they are defined once in `seed/identities.py`: RM A `rm.aisha` (the name the presentation's trace example already uses), RM B `rm.omar` and Team Lead `tl.layla`, all fictitious. T-010 seeds from the same module. The `sign_in` fixtures call `POST /api/auth/login` from plan §5.1, so they work from T-030 on; nothing uses them yet.

### 2026-12-09 · CHOICE · Each backend test starts from empty test databases
**By:** Claude · **Refs:** T-007, plan §11, [`tests/conftest.py`](../prototype/backend/tests/conftest.py)

`conftest.py` sets `DATABASE_SUFFIX=_test` before the settings load and refuses to run otherwise. Pending migrations are applied once per session; before each test that uses the app, every table but `alembic_version` in the four test databases is truncated as `job_admin`, the only role allowed to empty the audit log. The client is httpx over ASGI. With telemetry export off, the app now installs an in-process tracer provider, so every response still carries a trace ID (NFR-006). `make test` builds both test images first, so it always tests the current code.

### 2026-12-09 · MILESTONE · T-007 done: test harness and coverage report
**By:** Claude · **Refs:** T-007

`python scripts/dev.py test` (the target behind `make test` and `pnpm run test`) ran 8 backend tests (3 placeholder API tests against the test databases and 5 unit tests of the matrix parser) and 2 frontend placeholder tests, all passing, then printed the matrix: 0 covered, 2 manual (AS-4.1c, AS-8.5) and 136 missing (46 AS, 74 FR, 9 NFR, 7 SC). No placeholder test names a requirement.

### 2026-12-09 · CHOICE · Swagger UI is baked into the backend image
**By:** Claude · **Refs:** T-004, NFR-001, SC-007, [`app/api/docs.py`](../prototype/backend/app/api/docs.py)

This resolves the earlier OPEN "The API docs page loads Swagger UI from a CDN", found again in the run review: `make up` prints the docs URL, so an offline demo could open a blank page. A `swagger` build stage downloads `swagger-ui-dist` 5.36.0 from npm, checks it against the registry's published sha512 integrity, and keeps the bundle, the stylesheet, the favicon and the licence. The app serves them under `/api/docs/assets` and points its docs page there. Checked with `--network none`: the page references only local paths, and all four load. Run outside the image, the app falls back to FastAPI's default page. Alternative considered: the `swagger-ui-bundle` PyPI package, rejected as unmaintained since 2023.

### 2026-12-09 · PROBLEM · A second encoding slip garbled the T-004 to T-007 log entries
**By:** Claude · **Refs:** T-004 to T-007, [`coverage_matrix.py`](../prototype/backend/tests/coverage_matrix.py)

After the first slip, edits went through a small helper that wrote UTF-8 but read its input through Windows' default code page, so every `·`, `§` and `→` in the appended entries was stored as mojibake (`Â·`, `Â§`, `â†’`), as was one comment in `coverage_matrix.py`. The run review caught it when an Arabic label failed to match. The 44 affected lines were reversed exactly (cp1252 back to UTF-8), and a scan of every file changed in the run now finds no mojibake. The helper reads UTF-8 now.

### 2026-12-09 · MILESTONE · Run 1 (tickets 01–06, Track A) reviewed and closed
**By:** Claude · **Refs:** T-002 to T-007, [`implement-spec`](../.claude/skills/implement-spec/SKILL.md)

The end-of-run review covered the diff from `46c3325` on both axes. **Standards:** the follow-up page was labelled "Meeting follow-up" rather than the spec's "Post-Meeting Follow-up"; `Databases.sessions` (session factories) read like the user `sessions` table; the backend test service ignored `.env`, so changed database passwords would break `make test`; and the log encoding above. **Spec:** `/api/docs` loaded Swagger UI from a CDN (NFR-001), and no test covered the unhandled-error shape. All six were fixed in follow-up commits. Left as they are: the backend's `ApiError` and the frontend's `lib/api.ts` have no callers yet, since the first routes that use them arrive in run 3; the sign-in fixtures can't run until T-030.

### 2026-12-09 · CHOICE · Ticket 08 (T-011) now waits for tickets 10 and 11 too
**By:** Claude · **Refs:** [ticket 08](../.scratch/sme-rm-assistant/issues/08-t-011-seed-refresh-reset-and-bootstrap.md), T-021, T-022

T-011's bootstrap generates documents and runs `ingest --if-empty`, and reset ingests again, so its first check ("the first `make up` seeds and ingests") can't pass before T-021 and T-022 exist. Its `Blocked by:` line now names 10 and 11 as well, and run 2 builds the tickets in the order 07, 09, 10, 11, 08, 12. Alternative considered: building 08 first with ingestion stubbed out, rejected because its acceptance checks would have to be weakened.

### 2026-12-09 · PROBLEM · News tone used 'negative' where the spec says 'adverse'
**By:** Claude · **Refs:** T-010, T-005, spec §6.1, §7.1

The T-005 schema allowed news tones `positive`, `neutral` and `negative`, but spec §6.1 and §7.1 tag news as adverse, neutral or positive. Migration `crm/0002` swaps the check constraint (and would rename any existing `negative` rows); the model matches.

### 2026-12-09 · CHOICE · Seed data: 14 hand-written scenarios plus 10 generated fillers, one random generator per Customer
**By:** Claude · **Refs:** T-010, FR-100, FR-101, FR-103, spec §7.1, plan §5.12, [`seed/scenarios.py`](../prototype/backend/seed/scenarios.py), [`seed/generators.py`](../prototype/backend/seed/generators.py)

`seed/scenarios.py` lists 7 scenario Customers per RM, with a table of the Alerts each one is built to raise; every Alert Type appears 2–4 times, three Customers have two Alerts, and C-RM1-01, C-RM2-03 and C-RM1-05 match plan §5.12's examples. `filler_scenarios()` adds 5 Customers per RM with no Alerts (utilisation under 75%, reviews and expiries months away, payments within 0.4–1.6× their typical amount, only old news), so each RM has 12 Customers and at least 5 with none. Each Customer has its own random generator seeded from the data-set version and its code, so adding one doesn't reshuffle the rest. IDs are UUIDv5s of business keys (`seed/ids.py`). Result: 24 Customers, 52 Contacts, 3,522 transactions over 121 days, 37 Facilities, 9 past Call Reports with open Tasks, 8 news items.

### 2026-12-09 · CHOICE · Names come from curated lists; Faker only names counterparties
**By:** Claude · **Refs:** T-010, plan §2, spec §7.1

Plan §2 names Faker with `en_US` and `ar_AA`. `en_US` company names read as American, and `ar_AA` gives Arabic script, while generated content is in English (FR-111). So trade names and Contact names come from short curated lists of UAE-style names in Latin script, and Faker (`en_US`, seeded per Customer) only names payment counterparties. Emails use the reserved `.example` domain; phone numbers are random and fictitious.

### 2026-12-09 · CHOICE · Only the password hashes differ between two seeds
**By:** Claude · **Refs:** T-010, FR-001, FR-100

Each argon2id hash gets its own random salt, as FR-001 asks, so the "seed twice, identical rows" test compares everything except `password_hash` and `created_at`, and a separate test checks that every hash verifies against `DEMO_PASSWORD` and that no two are alike. Alternative considered: deterministic salts, rejected because it weakens the hashing to suit a test.

### 2026-12-09 · CHOICE · The distribution test checks the data against spec §6.1 directly
**By:** Claude · **Refs:** T-010, spec §6.1, §7.1, [`test_seed_dataset.py`](../prototype/backend/tests/unit/test_seed_dataset.py)

The Alert rules arrive in T-040, so the test evaluates the §6.1 detection table itself, in about 40 lines, as an independent check on the data. It confirms every Alert Type at least twice, a Customer with two or more Alerts, 10–14 Customers and at least 3 without Alerts per RM, and that moving the seed day by 30 days gives the same Alerts. T-040's rules must agree with it on seeded data (its AS-2.3 test).

### 2026-12-09 · MILESTONE · T-010 done: synthetic data generators and scenarios
**By:** Claude · **Refs:** T-010

`build_dataset(seed_day)` builds all of spec §7.1 in memory, and `seed/loader.py` writes it to the databases as `job_admin`. Ten new tests pass (18 in the suite), including loading into the test databases twice with identical rows, and the §7.1 distribution. The commit (`11b9370`) went out before these entries were written; they follow in their own commit.

### 2026-12-09 · CHOICE · Reference Document content: invented facts, one fact per section a question needs
**By:** Claude · **Refs:** T-020, FR-073, FR-074, spec §7.2, §8, [`docgen/content/`](../prototype/docgen/content/), [`app/llm/scripts/qa/`](../prototype/backend/app/llm/scripts/qa/)

The twelve `RD-xx.yaml` files hold the metadata of spec §7.2 plus 4–6 short sections each, made of paragraphs, bullets and at most one table. Every figure is invented (overdraft limit AED 500,000 in v1 against AED 750,000 in v2, excess regularised in 5 against 3 business days, working capital at 3-month EIBOR plus 3.25%, Team Lead discretion of 0.50%). Ingestion keeps each section as one passage (plan §5.10), so each fact a question needs sits in the section its script cites. The fourteen `PQ-xx.yaml` scripts are written now, in the shape plan §5.4 gives (sentences with `cite: {doc_id, section, quote}`), so T-042 only has to load them; PQ-12 and PQ-13 carry `outcome: not_found` and `blocked` instead of answers. The content never names the bank; the FR-072 notice comes from the renderers (T-021).

### 2026-12-09 · CHOICE · Backend images get `prototype/docgen` as a named build context
**By:** Claude · **Refs:** T-020, T-021, T-022, [`docker-compose.yml`](../docker-compose.yml), [`Dockerfile`](../prototype/backend/Dockerfile)

The backend builds from `prototype/backend`, but the quote test, ingestion and bootstrap all need `prototype/docgen`. Compose's `additional_contexts` passes it in as `docgen`, and the runtime stage copies it to `/app/docgen`; `app.config.DOCGEN_DIR` points there. Alternative considered: moving the build context up to `prototype/`, rejected because every `COPY` line and the `.dockerignore` would change for one extra folder.

### 2026-12-09 · PROBLEM · An unquoted `?` broke a YAML flow mapping
**By:** Claude · **Refs:** T-020

PQ-14 cites the heading `Q1. What is included in a business account package?`, and inside `{...}` YAML reads `?` as a key marker. The heading is now quoted.

### 2026-12-09 · OPEN · Sample the Reference Document content for plausibility
**By:** Claude · **Refs:** T-020, [ticket 09](../.scratch/sme-rm-assistant/issues/09-t-020-reference-document-content.md)

The ticket asks the user to look through a sample of the content. It doesn't block T-021, so the ticket is closed; suggested files are listed in its Comments. Any change to a cited sentence must keep `tests/unit/test_reference_content.py` green.

### 2026-12-09 · MILESTONE · T-020 done: Reference Document content
**By:** Claude · **Refs:** T-020

Twelve content files and fourteen scripted answers. Eight new tests check the §7.2 metadata, that every scripted quote is in its cited section, that answers cite exactly their expected sources per role, that RM answers never cite RD-10, that v1 and v2 differ in limits, and that RD-12 alone holds one planted line, which PQ-14 never quotes. 26 backend tests pass.

### 2026-12-09 · CHOICE · Byte-identical DOCX: the zip is rewritten with fixed entry times
**By:** Claude · **Refs:** T-021, R-3, FR-070, [`render_docx.py`](../prototype/docgen/render_docx.py)

Fixed core properties aren't enough: python-docx writes each zip entry with the current time, so two runs a minute apart differ. `render_docx` saves to memory and rewrites the zip with every entry dated 1980-01-01, the earliest a zip allows. PDFs use reportlab's `invariant=1` (fixed creation date and file ID), and Markdown is plain text. All twelve files come out byte-identical, so R-3's text-comparison fallback isn't needed. Core properties and PDF metadata carry the document ID, title, owner, status and the notice; DOCX dates are the effective date.

### 2026-12-09 · CHOICE · The docs job runs in the backend image, with `prototype/docgen` mounted
**By:** Claude · **Refs:** T-021, FR-075, [`docker-compose.yml`](../docker-compose.yml)

reportlab, python-docx and Jinja2 join the backend's dependencies (ingestion needs python-docx and pypdf anyway, T-022), so `docgen` is a plain package that runs as `python -m docgen.generate` in the backend image. The new `docs` service (profile `seed`, no database) mounts `./prototype/docgen` so the output lands in the repo. A YAML anchor `x-backend-build` now holds the backend build settings that the API and the jobs share. Filenames are `RD-02_sme-overdraft-policy_v2.0.pdf`: ID, title and version, for the filename fallback of plan §5.10.

### 2026-12-09 · PROBLEM · `make docs` ran an old image
**By:** Claude · **Refs:** T-021, [`scripts/dev.py`](../scripts/dev.py)

`docker compose run` reuses an existing image, so the first `make docs` ran the T-020 image without python-docx and failed with `ModuleNotFoundError`. Every one-off job in the wrapper now runs with `--build`, which costs a second or two when nothing changed and means a job always runs the current code.

### 2026-12-09 · CHOICE · A test fails when the committed output is stale, and quotes are checked after rendering
**By:** Claude · **Refs:** T-021, FR-074, FR-075, [`test_docgen.py`](../prototype/backend/tests/unit/test_docgen.py)

Because generation is byte-identical, `test_FR_075_committed_output_matches_the_content` regenerates into a temporary folder and compares it with `docgen/output/`, so editing content without running `make docs` fails `make test`. Another test extracts the text of every rendered file (pypdf, python-docx) and finds each scripted quote in it, whitespace collapsed, which catches a renderer that splits or drops text before ingestion (T-022) depends on it.

### 2026-12-09 · MILESTONE · T-021 done: document renderers and generation
**By:** Claude · **Refs:** T-021

`make docs` writes 5 PDFs, 4 DOCX and 3 Markdown files to `prototype/docgen/output/` (committed). Two runs give the same SHA-256 for every file. Page 1 of RD-02 (rendered with poppler) and RD-09 (opened and converted by LibreOffice) show the banner, the header notice and the metadata table. Seven new tests; 33 backend tests pass.

### 2026-12-09 · MILESTONE · Run 2 resumed after the usage limit
**By:** Claude · **Refs:** run 2 (tickets 07–12)

Run 2 stopped after T-021 when the usage limit was reached, and resumed from the repo state: tickets 07, 09 and 10 done, run start `01ef14d`. Next: 11, 08, 12, then the review.

### 2026-12-09 · CHOICE · Injection and personal-data detection start in `app/guardrails/`, detect-only
**By:** Claude · **Refs:** T-022, T-033, FR-050, FR-051, FR-082, [`injection.py`](../prototype/backend/app/guardrails/injection.py), [`pii.py`](../prototype/backend/app/guardrails/pii.py)

Plan §5.10 has ingestion scan with `InjectionScreen` and `PiiMasker`, which T-033 owns. Ingestion only needs detection, so `InjectionScreen.scan` (four instruction-override pattern families) and `detect_pii` (Emirates ID, IBAN, UAE phone, email) are built now where T-033 expects them; T-033 adds masking with typed placeholders, blocking, audit and trace steps on top. A passage is quarantined for injection (FR-082) and, following plan §5.10's "flagged passages", for personal data too: a policy document has no business holding any. No generated document trips the personal-data check.

### 2026-12-09 · CHOICE · Parsing: headings and paragraphs rebuilt per format, checked against the content files
**By:** Claude · **Refs:** T-022, FR-080, [`parse.py`](../prototype/backend/ingestion/parse.py)

PDF: pypdf page text, without the notice and footer lines; numbered lines (`3. Overdraft limits`) are headings, and wrapped lines are rejoined into paragraphs that end at a sentence end or a bullet. DOCX: `iter_inner_content()` walks paragraphs and tables in order, with `Heading n` styles as the path. Markdown: front matter for metadata, markdown-it tokens for `##` headings, paragraphs, list items and table rows. Table rows become `cell | cell` lines, as in the content files. A unit test parses every generated file and finds each sentence, bullet and table cell of the content in the matching section. `section_path` is the heading itself (joined with ` > ` for nested headings), so the scripted citations' `section` matches it exactly; an acceptance test checks that every scripted quote is in an unquarantined passage of its cited section after ingestion (plan §11).

### 2026-12-09 · CHOICE · Ingestion rules: hash decides unchanged, (doc ID, version) decides changed, metadata status is kept
**By:** Claude · **Refs:** T-022, FR-081, FR-083, FR-084, [`index.py`](../prototype/backend/ingestion/index.py), [`runs.py`](../prototype/backend/ingestion/runs.py)

A file whose SHA-256 is already stored is unchanged. Otherwise it's parsed: an existing (doc ID, version) is replaced with its passages (changed); a new one is added. After the run, every version but the newest of each doc ID becomes Superseded, comparing versions as numbers. RD-01 and RD-02 have different IDs in spec §7.2, so RD-01 is Superseded from its own metadata, which ingestion keeps. Each file is one transaction, so a failure leaves nothing half-written; a failed file is recorded with its reason and the job still exits 0. With no header block, metadata comes from the filename with access Restricted, so an unknown file fails closed. What gets embedded is title, heading and text together. `make ingest` also applies pending migrations first, so it works before bootstrap (T-011) exists. Files removed from `docgen/output/` are not deleted from the index; nothing in the spec asks for it.

### 2026-12-09 · PROBLEM · The HNSW index of plan §5.10 was missing
**By:** Claude · **Refs:** T-022, T-005, plan §5.10

The T-005 schema had the GIN index for full-text search but no vector index. Migration `knowledge/0002` adds `ix_passages_embedding` (HNSW, `vector_cosine_ops`, matching the retriever's `<=>`), and the model declares it.

### 2026-12-09 · MILESTONE · T-022 done: ingestion pipeline
**By:** Claude · **Refs:** T-022

`make ingest` on the dev database: 12 added and 1 passage quarantined in 3.0 s, then `0 added, 0 changed, 12 unchanged`. Fifteen new tests (7 unit, 8 acceptance) cover every Done-when item: 12 documents with RD-01 Superseded and 384-dimension embeddings, a second run with 12 unchanged, one edited file changed alone, a new version superseding the old, a corrupt PDF recorded as failed while 12 others succeed, RD-12's Q6 quarantined and nothing else, and `--if-empty`. 48 backend tests pass.

### 2026-12-09 · CHOICE · Reset drops and recreates the databases in two hops, with the backend stopped
**By:** Claude · **Refs:** T-011, FR-105, AS-8.2, [`jobs/reset.py`](../prototype/backend/jobs/reset.py), [`scripts/dev.py`](../scripts/dev.py)

The init script revokes CONNECT on `postgres` from PUBLIC, so `job_admin` has no neutral database to run `DROP DATABASE` from, and connecting to `template1` would block `CREATE DATABASE` from it. Reset works from the first store to rebuild the other three, then from a rebuilt one to rebuild the first. New databases copy template1, so pgvector comes with them, and CONNECT is revoked and granted again as at init. `job_admin` can't end the backend's `app_rw` sessions, so `make reset` stops the backend first and starts it again afterwards if it was running; the job explains the error if a database is still in use. Alternatives considered: truncating every table (rejected: it doesn't recover from a broken migration history, which is what a reset is for), and granting `pg_signal_backend` to the job role (rejected: wider rights, and only fresh volumes would get it).

### 2026-12-09 · CHOICE · Seed, refresh and bootstrap rules
**By:** Claude · **Refs:** T-011, FR-102, FR-104, FR-105, AS-8.1a, AS-8.2b, [`jobs/`](../prototype/backend/jobs/)

Seed does nothing when `seed_state` has its row. With no row, it first clears the business data and users, in case an earlier seed stopped half-way, then loads everything and writes the marker. Refresh truncates `crm`, `core_banking` and `digest_cache`, reloads the first two for today and updates the marker; users keep their rows and password hashes, and Drafts, traces, audit events, eval runs and the knowledge base aren't touched. Refresh also wipes Call Reports, Tasks and emails the app committed to `crm`, since AS-8.2b says CRM data is wiped. On a database that was never seeded, refresh seeds. Bootstrap generates documents only if `docgen/output/` is empty, migrates, seeds once, ingests with `--if-empty` and prints the stale warning when the seed day is more than `SEED_STALE_DAYS` old (7 days is not stale). `today` is the container's date (UTC).

### 2026-12-09 · PROBLEM · The second `make up` printed the first run's bootstrap log too
**By:** Claude · **Refs:** T-011, AS-8.1a, [`scripts/dev.py`](../scripts/dev.py)

`compose up` restarts the same exited bootstrap container, and `compose logs` shows every run of it, so "seeded" appeared above "skipped". `make up` now removes the old bootstrap container first, so only this run's lines are printed.

### 2026-12-09 · MILESTONE · T-011 done: seed, refresh, reset and bootstrap
**By:** Claude · **Refs:** T-011

Compose gains `bootstrap` (profile `app`; the backend waits for it to complete successfully), `refresh` and `reset` (profile `seed`); jobs share the anchor `x-job`. On the dev stack: the first `make up` seeded 24 Customers, the second printed skipped for seed and ingest; `make refresh` re-seeded; `make reset` stopped the backend, rebuilt the four databases, migrated, seeded, ingested 12 documents and restarted the backend, healthy; with the seed day set 8 days back, `make up` printed the warning. Six new acceptance tests cover the same against the test databases, including a Draft that survives refresh and points at the same Customer ID; 54 backend tests pass.

### 2026-12-09 · CHOICE · Retriever details: OR-ed full-text query, deterministic ties, exclusions counted among unfiltered candidates
**By:** Claude · **Refs:** T-023, FR-004, FR-022, FR-025, plan §5.4, [`hybrid.py`](../prototype/backend/app/retrieval/hybrid.py), [`rrf.py`](../prototype/backend/app/retrieval/rrf.py)

`websearch_to_tsquery` joins words with AND, so a full question rarely matches any passage; the retriever turns its `&` into `|` and lets `ts_rank_cd` rank by coverage. Both searches break ties by document, version and position: breaking them by passage UUID made the PQ-09 result change between ingestions. The excluded counts (FR-004, FR-025) come from running the same two searches without the filter and classifying what the filter removed (superseded, then restricted, then quarantined); only counts leave the retriever. The retriever takes the allowed access levels as an argument; T-031's `AccessPolicy.allowed_access_levels` will supply them. It runs as `app_rw`, which may only read `knowledge`. RRF breaks equal scores by the better single rank, then by list order.

### 2026-12-09 · PROBLEM · Two scripted answers cited passages that retrieval doesn't return for their question
**By:** Claude · **Refs:** T-023, T-020, FR-023, AS-3.7, [`RD-10.yaml`](../prototype/docgen/content/RD-10.yaml), [`PQ-06.yaml`](../prototype/backend/app/llm/scripts/qa/PQ-06.yaml), [`PQ-09.yaml`](../prototype/backend/app/llm/scripts/qa/PQ-09.yaml)

A new test retrieves every question for each role and checks that the cited sections are in the top 5, since citation verification (T-042) only accepts retrieved passages. PQ-06 cited the two "Types offered" sections, which rank below 8; it now cites RD-06 §1, RD-07 §3 "Use for importers" and RD-06 §3, which rank 1, 2 and 4. For the Team Lead's PQ-09, RD-10 spoke of a "margin reduction" for a "relationship of at least 5 years" while the question asks about a "discount" for a "long-standing Customer", so RD-10 §2 sat at the cut-off and §3 never made it. RD-10 now uses the discount wording a pricing-exceptions guideline would, with the Head of SME Banking rule moved into §2 (the old §4 is now §3); RD-10 §2 ranks 2nd. `docgen/output/` is regenerated.

### 2026-12-09 · OPEN · The default relevance threshold of 0.45 would let PQ-12 through
**By:** Claude · **Refs:** T-023, T-042, T-061, FR-024, AS-3.4, `QA_MIN_SIMILARITY`

Best cosine similarity in the top 5, as an RM: PQ-12 (cryptocurrency, should be refused) 0.453; the answerable questions from 0.566 (PQ-09) to 0.906 (PQ-01); PQ-13 0.381 (blocked earlier anyway). With the default 0.45, PQ-12 would not be refused. T-061 calibrates the threshold with the eval set, but T-042's AS-3.4 test comes first: a value around 0.50 separates today's numbers. Not changed here, since the threshold check isn't part of T-023.

### 2026-12-09 · MILESTONE · T-023 done: hybrid retriever
**By:** Claude · **Refs:** T-023

`HybridRetriever.retrieve(query, allowed_access_levels)` returns the top 5 passages with fused score, cosine and both ranks, the best cosine, and the excluded counts. Tests: fusion order, ties and scores (3 unit tests); PQ-01 returns only v2 with RD-02 §3 first and superseded passages counted; an RM never gets RD-10 and sees a restricted count, a Team Lead gets it; the quarantined Q6 never comes back; every scripted citation is in the top 5 for its question and role (6 acceptance tests). 63 backend tests pass.

### 2026-12-09 · MILESTONE · Run 2 (tickets 07–12) reviewed and closed
**By:** Claude · **Refs:** T-010, T-011, T-020, T-021, T-022, T-023, `git diff 01ef14d..HEAD`

The end-of-run review read the whole diff on the two axes of the review skill, without subagents.

**Standards** (repo standards and the smell baseline):
- Duplicated code: five test files each loaded the Q&A scripts and collapsed whitespace their own way. Now `tests/qa_scripts.py` (`2b41604`).
- Duplicated code: six places created and disposed a job-role engine; four printed the `[migrate]` lines. Now `app.db.engines.job_engine` and `jobs.migrate.describe` (`82f3781`).
- Duplicated constants: ingestion kept its own copy of the FR-072 notice and the header labels. It now imports them from `docgen/model.py`, the one place that defines the header block (`82f3781`).
- Glossary: RD-08 called the Facility a "revolving credit line" (avoided term). It now says "revolving Facility"; RD-08 regenerated (this commit).
- Kept as judgement calls: access levels stay plain strings until T-031 brings `AccessPolicy`; `source`/`SourceFile` in ingestion names a file, not a Reference Document.

**Spec** (each ticket's criteria and `Delivers:` IDs):
- FR-140 and FR-141, on ticket 08's line, had no test. `tests-backend` now mounts the Compose file, Makefile, `package.json` and `scripts/` read-only, and tests check the profiles, the backend waiting on bootstrap, and the nine wrapper commands in dev.py, make and pnpm (`0828509`). The eval profile has only Postgres until the eval harness arrives.
- Ticket 08's "generate documents if missing" had no test. Bootstrap now takes the documents folder, and a test runs it on an empty one: 12 generated, 12 ingested (`0828509`).
- Nothing found unasked-for beyond what is logged as CHOICE (detect-only guardrails, `--build` on one-off jobs, the HNSW index). The PQ-12 threshold question stays OPEN for T-042/T-061.

67 backend tests and 2 frontend tests pass through `make test`.

### 2026-12-09 · CHOICE · The audit writer arrives with sign-in; each event commits on its own
**By:** Claude · **Refs:** T-030, T-032, FR-061, [`audit/writer.py`](../prototype/backend/app/audit/writer.py)

Sign-in has to audit before T-032, which owns the audit writer, so `record_audit` is built now where plan §4 puts it: one `audit_events` row stamped with the request's OpenTelemetry trace ID. Each event is written in its own transaction, so a refusal or failure is still recorded when the request itself answers with an error. T-032 adds the trace recorder around it.

### 2026-12-09 · CHOICE · Sign-in details beyond plan §5.1
**By:** Claude · **Refs:** T-030, FR-001, FR-006, FR-007, AS-1.1b, AS-1.1d, [`api/auth.py`](../prototype/backend/app/api/auth.py), [`auth/`](../prototype/backend/app/auth/)

- The cookie is `rm_session`, `HttpOnly`, `SameSite=Strict`, path `/`, and not `Secure`, because the prototype is served over plain HTTP on localhost. It has no expiry of its own; the server ends the session after `SESSION_IDLE_MINUTES` without a request, and every authenticated request restarts that clock.
- An unknown username is checked against a decoy argon2 hash, so it takes as long as a wrong password, and both get the same 401 message. The audit row keeps the reason (`unknown_user` or `wrong_password`), which only the audit log sees.
- A new sign-in ends any session the browser already had.
- With quick sign-in off, `/auth/demo-login` answers 404 and the attempt is audited as a failed `demo_quick` sign-in.
- `/auth/config` also returns the seeded identities for the "Demo only" panel (AS-1.1), which plan §7 left out; the list is empty when quick sign-in is off. `/me` returns the user and, for a Team Lead, the team's RMs (AS-1.4).
- A missing cookie answers `unauthenticated`, while an expired or unknown session answers `session_expired`, so the UI can say why.

### 2026-12-09 · CHOICE · Tests seed through a `seeded` fixture and read the audit log directly
**By:** Claude · **Refs:** T-030, plan §11, [`conftest.py`](../prototype/backend/tests/conftest.py), [`tests/db.py`](../prototype/backend/tests/db.py)

The data set for 9 December 2026 is built once per test session and loaded before each test that signs in; `sign_in` now depends on it. The audit log has no API, so `tests/db.py` reads it (and moves session times back for the idle-expiry test) as the job role.

### 2026-12-09 · MILESTONE · T-030 done: sign-in and sessions
**By:** Claude · **Refs:** T-030

Nine acceptance tests cover AS-1.1, AS-1.1a, AS-1.1b (wrong password and unknown user), AS-1.1c, AS-1.1d (an app built with quick sign-in off), AS-1.5, FR-001 and FR-007's idle expiry. On the dev stack through nginx: config, password sign-in with the cookie flags, `/me` and sign-out all work. 76 backend tests pass.

### 2026-12-09 · CHOICE · The Portfolio check sits in the adapters, which audit their own refusals
**By:** Claude · **Refs:** T-031, FR-002, FR-003, NFR-005, [`adapters/base.py`](../prototype/backend/app/adapters/base.py), [`access/policy.py`](../prototype/backend/app/access/policy.py)

`AccessPolicy` is pure (three static checks on a `Principal`). The adapters enforce it: every read method passes its Customer IDs to `require_customers` before any query, which audits an `access_denied` event and raises `AccessDenied`. The refusal is recorded wherever the call came from, the API or (later) an agent tool, and an exception handler turns it into `403 forbidden` with no data. An ID out of scope is refused whether or not it exists, so a refusal says nothing about the Customer. The Principal holds the in-scope RM IDs and Customer IDs, resolved once per request by `CrmAdapter.scope_of`, the one CRM read that takes no Principal, because it is what builds one. `/customers?rm_id=` lets a Team Lead narrow the list to one RM (AS-1.4); an RM naming anyone else is refused. Adapters return frozen Pydantic records, never ORM rows.

### 2026-12-09 · CHOICE · Adapter methods: overdraft positions are the overdraft Facility; KnowledgeAdapter wraps the retriever
**By:** Claude · **Refs:** T-031, plan §5.2, [`adapters/`](../prototype/backend/app/adapters/)

The data has no balances apart from Facilities, so `overdraft_positions` returns each Customer's `overdraft` Facility (limit and drawn amount) and takes no `as_of`; T-040 can add one if a rule needs it. `payments(principal, ids, since)` joins transactions to accounts inside `core_banking`. `KnowledgeAdapter.retrieve(principal, query)` calls the T-023 retriever with the levels `allowed_access_levels` gives; `passage()` refuses and audits a passage of a document the Principal may not see, as if it didn't exist; `documents()` gives only ID, title and access level for those. `search_fts`/`search_vector` stay inside the retriever rather than becoming adapter methods.

### 2026-12-09 · MILESTONE · T-031 done: access policy and adapters
**By:** Claude · **Refs:** T-031

`/customers` and `/customers/{id}` are served through the CRM adapter. Eight acceptance tests: RM A sees only their Portfolio; every RM B Customer (and an unknown ID) is refused through the API with a 403 and no data, and audited with the trace ID; nine adapter calls with an RM B Customer are each refused and audited; a Team Lead sees both Portfolios and can narrow to one RM; adapters return only in-scope data; the knowledge adapter keeps RD-10 from an RM; and each store is its own database. Three unit tests cover the policy, including FR-005. 87 backend tests pass.

### 2026-12-09 · CHOICE · A use case opts into a trace with `recording(...)`; every step is also a span
**By:** Claude · **Refs:** T-032, FR-060, FR-062, NFR-006, AS-5.1, AS-5.2, [`tracing/recorder.py`](../prototype/backend/app/tracing/recorder.py)

Plan §5.9 says "per request", but only assistant responses need a trace (FR-060), and a streamed Q&A answer ends after its handler returns. So a use case wraps its work in `async with recording(databases, kind, user_id)`, which opens an `assistant <kind>` span, puts the `TraceRecorder` in a context variable, and saves the trace when the block ends, even if it failed. A failed save is logged and doesn't fail the response. The trace ID is that span's OpenTelemetry trace ID, which inside a request is the request's, and the same ID the audit writer and error bodies use. `recorder.step(kind, name)` times a step, numbers it in starting order and opens a `<kind> <name>` span, so the dashboard shows the trace drawer's steps under the same trace (AS-5.2); `recorder.add(...)` records one that has no timing of its own. A step has the plan's fields plus `detail` for structured extras (scores, filter reasons, the mock label). Masking what goes into the summaries is T-033's job.

### 2026-12-09 · CHOICE · A trace is shown to its owner and the owner's Team Lead
**By:** Claude · **Refs:** T-032, FR-060, [`api/traces.py`](../prototype/backend/app/api/traces.py), [`access/policy.py`](../prototype/backend/app/access/policy.py)

Plan §5.9 says "subject to access checks" without the rule. `AccessPolicy.can_see_records_of` applies the Portfolio rule's shape to records: an RM sees their own, and a Team Lead also those of the team's RMs. Drafts (T-044) will use the same rule for viewing. Anyone else, or an unknown ID, gets a 403 that is audited as `access_denied` on `trace:<id>`.

### 2026-12-09 · MILESTONE · T-032 done: trace recorder, audit writer and trace API
**By:** Claude · **Refs:** T-032

Acceptance tests use a probe route that records a step and an audit event: the saved trace, the audit row and the exported spans (the request's and the step's) share the request's trace ID; only the owner and their Team Lead may read it; audit rows carry identity, action, outcome and time. On the dev stack, one probe request (audit action `trace_check`, trace kind `probe`) produced the trace and the audit row in Postgres and, under the same ID in the Aspire Dashboard's telemetry API, the `POST /api/probe`, `assistant probe` and `input question` spans. 91 backend tests pass.

### 2026-12-09 · CHOICE · Guardrail semantics: `passed` is what the check found, `blocked` whether the flow stops
**By:** Claude · **Refs:** T-033, FR-050–FR-055, plan §5.8, [`guardrails/`](../prototype/backend/app/guardrails/)

Every guardrail returns plan §5.8's `GuardResult`. A flagged passage fails the injection check without blocking: it is dropped and the answer goes on (FR-051). Personal-data masking always passes and never blocks; its detail counts what was masked by kind. Blocks raise `GuardrailBlocked` and are audited as `guardrail_blocked`, with the guardrail as the target and its detail (pattern names, counts, schema errors, never the text). A below-threshold retrieval is a block too: nothing may be generated after it (FR-024), and FR-061 audits guardrail blocks. The Q&A use case (T-042) turns that block into the "not found in CBD policy" answer. Details:
- **Threshold:** passes when the best cosine is strictly *above* `QA_MIN_SIMILARITY`, as FR-024 words it.
- **Injection score:** the number of pattern families matched; user input scoring 1 or more is blocked. `role_override` was narrowed to "you are now" followed by a role such as admin or developer, so "you are now eligible for the reduced fee" passes; every ingestion test still holds, and RD-12's planted line is still quarantined.
- **Masking:** one `PiiMasker` per request, so a value keeps its placeholder across texts (`[EMAIL_1]`). Spacing is ignored when deciding two values are the same; numbering is per kind; overlapping matches keep the earlier, then the longer. Only the masker that masked a value can restore it.
- **Order in `screen_input`:** the input step is recorded already masked (AS-5.1), the injection check runs on the raw text and blocks before anything else, then the masking result is recorded.

### 2026-12-09 · CHOICE · AccessGuard runs inside every adapter read and leaves one trace step per call
**By:** Claude · **Refs:** T-033, T-031, FR-055, [`guardrails/access.py`](../prototype/backend/app/guardrails/access.py)

T-031's Portfolio check moved from the adapter base into `AccessGuard`, which the adapters call before every query. So every adapter call, from a route or from an agent tool, records an `access_guard` step (pass or fail) in the current trace, and a refusal is audited and raised as before. `refuse()` moved with it. Outside a recorded response the step is skipped. A Digest that reads many Customers therefore shows one access step per adapter call, which is what AS-5.1 asks for ("guardrail checks with pass or fail").

### 2026-12-09 · CHOICE · `QaAnswer` carries its citations; schemas forbid extra fields
**By:** Claude · **Refs:** T-033, FR-052, FR-054, plan §5.13, [`schemas/llm.py`](../prototype/backend/app/schemas/llm.py)

Plan §5.13's `QaAnswer` has sentences with `citation_ids` but nowhere to say what is cited, and the verifier needs doc ID, section and quote. So `QaAnswer` gains `citations: [{id, doc_id, section, quote}]`, and a validator checks that every marker a sentence uses is defined. Every schema refuses unknown fields, so a model output can't carry anything beyond its schema, such as Alerts or an order in a Digest narrative (AS-2.4). Validation errors are reported by field path and error type only.

### 2026-12-09 · MILESTONE · T-033 done: guardrails
**By:** Claude · **Refs:** T-033

`app/guardrails/` now has `PiiMasker`, `InjectionScreen`, `CitationVerifier`, `RelevanceThreshold`, `SchemaValidator`, `AccessGuard` and `GuardrailPipeline`, plus the plan §5.13 schemas. 35 unit tests check that each guardrail catches its patterns (every kind of personal data, each injection family, unresolved citations, invalid schemas) and lets harmless figures and phrases through. Seven acceptance tests run them inside a recorded response: every guardrail leaves a pass step; each blocking guardrail leaves a fail step and an audit row with the trace ID; an injection blocks before any later step; an access refusal is a failed `access_guard` step. 133 backend tests pass.

### 2026-12-09 · CHOICE · The mock routes on `metadata.task` to scripts the use cases register
**By:** Claude · **Refs:** T-034, FR-120, FR-121, FR-122, plan §5.6, [`llm/mock_client.py`](../prototype/backend/app/llm/mock_client.py), [`llm/factory.py`](../prototype/backend/app/llm/factory.py)

MAF 1.27's `ChatOptions` has a `metadata` field, so an agent run passes `options={"metadata": {"task": ..., <routing keys>}}` and the mock hands a `MockRequest` (task, metadata, latest user prompt, offered tools, tool results so far) to that task's script, which returns `MockReply.say(text)` or `MockReply.call(tool, **arguments)`. The client takes its scripts as `handlers`, so the Q&A, Digest and Follow-up scripts arrive with T-041 to T-043, where their content lives. A request with no script for its task raises, rather than answering something made up. Text streams word by word (each word keeps its trailing whitespace), with `MOCK_FIRST_TOKEN_MS` before the first update and `MOCK_TOKEN_DELAY_MS` between the rest; a tool call is one update after the first-token delay. `create_chat_client` returns the mock for `LLM_PROVIDER=mock`, raises `NotImplementedError` for `foundry` (pointing at ADR-0003), and `ValueError` for anything else; the `FOUNDRY_*` settings stay unread, and the `.env.example` comment now says so instead of suggesting `foundry` works.

### 2026-12-09 · CHOICE · Model and tool steps are recorded by MAF middleware on the agent, not by the mock
**By:** Claude · **Refs:** T-034, FR-062, FR-123, AS-5.1, [`llm/trace.py`](../prototype/backend/app/llm/trace.py), [`agents/runner.py`](../prototype/backend/app/agents/runner.py)

A chat middleware adds one `model` step per chat call, named "MODEL (MOCK)" when the client's provider is `mock`, with the latest message as input, the answer (or "tool call: <name>") as output, and provider, model and task in its detail. When streaming, it finishes the step from a stream result hook. A function middleware wraps each tool call in a timed `tool` step with its arguments and result summary. Summaries are cut to 500 characters. Because this sits on the agent, a Foundry client would be traced the same way. `build_agent` gives every agent this middleware, and `run_structured` is the one way to get structured output: it masks the prompt through the guardrail pipeline, streams the run (an optional `on_token` sees progress only), and validates the whole text against the schema, so the mock's output is checked exactly as a real model's would be (FR-123).

### 2026-12-09 · MILESTONE · T-034 done: mock chat client
**By:** Claude · **Refs:** T-034

Six unit tests cover routing by task and metadata, a loud failure for an unknown task, emitted tool calls, tool results handed back to the script, streaming delays, and the provider switch. Two acceptance tests: an agent on the mock masks the prompt, asks for a tool, gets its result through MAF's tool loop, streams a narrative and returns a valid `DigestNarrative`, and its saved trace reads `pii_masker`, `MODEL (MOCK)`, the tool step, `MODEL (MOCK)`, `schema_validator`, with no personal data in it; telemetry has two `chat mock-1` spans with provider `mock` and an `execute_tool` span in the same trace. A mock output that breaks its schema is blocked. 141 backend tests pass.

### 2026-12-09 · MILESTONE · Run 3 (tickets 13–17) reviewed and closed
**By:** Claude · **Refs:** T-030, T-031, T-032, T-033, T-034, `git diff 580c536..HEAD`

The end-of-run review read the whole diff on the two axes of the review skill, without subagents.

**Standards** (repo standards and the smell baseline):
- Duplicated code: two test files each attached their own in-memory span exporter to the tracer provider, and three defined `saved_steps`. Now the `spans` fixture in `conftest.py` and `tests/db.saved_steps` (`e61d11e`).
- The model-call middleware would have failed on a call whose `metadata` option is `None`, and built its input summary in one nested conditional. Now `_latest_message` and a safe read of the task tag (this commit).
- Kept as judgement calls: `SignedInUser`, `Principal` and the `/me` person model repeat the identity fields (a Principal is resolved per request and stays immutable); roles stay the strings `rm` and `team_lead`, as in the schema's check constraint; the generic request dependencies (`AppDatabases`, `AppSettings`, `AssistantDb`) live in `auth/dependencies.py` next to the one that needs them all; `CrmAdapter.portfolio` runs the access check on the Principal's own Customer IDs, which can't fail but keeps every adapter read on the same path and in the trace.

**Spec** (each ticket's criteria and `Delivers:` IDs):
- FR-060 and AS-5.1 list "passages retrieved with their search scores and filter reasons" in the trace, and nothing recorded a retrieval step. `KnowledgeAdapter.retrieve` now records a `retrieval` step with each passage's fused score, cosine and both ranks, the best similarity, and the excluded counts by reason, never restricted content; a new acceptance test checks it as an RM on the RD-10 question (`82a079b`).
- Not asked for, and logged as CHOICE: the identity list in `/auth/config`, the `session_expired` error code, `citations` in `QaAnswer`, and the Q&A, Digest and Follow-up mock scripts left to T-041 to T-043.
- FR-005 is a policy rule with a unit test; the approval routes that enforce it arrive with T-044.

142 backend tests pass.

### 2026-12-09 · DECISION · The relevance threshold is 0.50
**By:** User · **Refs:** FR-024, FR-053, AS-3.4, T-042, T-061, `QA_MIN_SIMILARITY`, [`config.py`](../prototype/backend/app/config.py), [plan §5.4](../specs/plan.md)

This resolves the OPEN "The default relevance threshold of 0.45 would let PQ-12 through". Measured again for both roles on the generated knowledge base: PQ-12 scores 0.453 as an RM and as a Team Lead; the answerable questions score from 0.566 (PQ-09) to 0.906 (PQ-01), the same for both roles; PQ-13 scores 0.381 and 0.324 but is blocked earlier by the injection screen. `QA_MIN_SIMILARITY` is now 0.50 in the settings default, `.env.example` and plan §5.4 and §9.3, with about 0.05 of margin on each side. The FR-053 unit test now checks the measured scores against the configured value. The margin is narrow, so T-061 still confirms the value with reworded questions; if they overlap, the fix belongs there (for example, also requiring a full-text match) rather than in a different threshold.

### 2026-12-09 · MILESTONE · Open log entries reviewed
**By:** Claude · **Refs:** [`logs/`](./)

All seven OPEN entries in `logs/` were checked. Only one is still open: the sample review of the Reference Document content (above, T-020). How the others were closed:
- `spec.md` review ([02](./02-specification.md)): closed by "`spec.md` approved".
- `plan.md` and `tasks.md` reviews ([03](./03-planning.md)): closed by "`plan.md` approved" and "`tasks.md` approved, Phase 03 closed".
- Presentation review ([04](./04-presentation.md)): closed by "Presentation reviewed, Phase 04 closed".
- Swagger UI from a CDN (above, T-004): closed by "Swagger UI is baked into the backend image"; `/api/docs` loads only from `/api/docs/assets`.
- Relevance threshold (above, T-023): closed by the DECISION above.

### 2026-12-09 · CHOICE · How spec §6 reads where it leaves room
**By:** Claude · **Refs:** T-040, FR-010–FR-013, spec §6, [`alerts/rules.yaml`](../prototype/backend/app/alerts/rules.yaml), [`alerts/rules.py`](../prototype/backend/app/alerts/rules.py), [`alerts/scoring.py`](../prototype/backend/app/alerts/scoring.py)

- **Windows:** "within N days" includes day N. "The last 3 days" and "the last 7 days" are the Digest date and the 2 (or 6) days before it. The unusual-payment average is over payments out in the 90 days before that window, so the payment being judged doesn't raise its own baseline; with no baseline payments there is no Alert.
- **Bands:** exactly 100% utilisation is Medium and exactly 90% is nothing, since the spec says "> 100%" and "> 90%". A KYC Review due today is Medium (not yet passed). An already-expired Facility counts as a High Facility Expiry with the overdue factor, rather than dropping out of the Digest; the seed data has none.
- **Urgency:** an overdraft over its limit is "already breached" (1.5); an overdue KYC Review or expired Facility is "overdue" (1.5); one due within 7 days gets 1.2; an Unusual Payment and Customer News always get 1.0.
- **One Alert per Facility** that is expiring, and per news item; for Unusual Payment, one Alert naming the largest qualifying payment.
- **Ranking:** scores are kept to 6 decimals so equal sums compare equal; after Priority Score, highest single severity and Customer name (case-insensitive), the Customer code breaks any remaining tie, so the order is total. Inside an entry, Alerts are listed highest score first.
- **Configuration:** every threshold, weight and factor is in `rules.yaml`; rule descriptions in Alerts are built from those values, so changing a threshold changes what the trace says.

### 2026-12-09 · CHOICE · The spec §6.1 reference from the seed tests becomes the rules' test oracle
**By:** Claude · **Refs:** T-040, T-010, [`tests/spec_reference.py`](../prototype/backend/tests/spec_reference.py)

T-010 wrote an independent reading of spec §6.1 to check the seed distribution. It moved to `tests/spec_reference.py`, and an acceptance test checks that the product's rules, reading the same data through the adapters, raise exactly the same Alerts for all 24 seeded Customers.

### 2026-12-09 · MILESTONE · T-040 done: alert rules and scoring
**By:** Claude · **Refs:** T-040

`app/alerts/` has the Alert model, five pure rules, the scoring and ranking, and a loader that reads a Portfolio through the CRM and core banking adapters. 49 unit tests with hand-worked values cover every band of every Alert Type, the urgency and exposure factors, the alert score, the Priority Score and both tie-breaks. On seeded data, C-RM1-01 gets a High Overdraft Limit Breach at 104% (AS-2.3), the rules match the reference for every Customer, and two builds give identical results. 193 backend tests pass.

### 2026-12-09 · CHOICE · One trace per Digest build, with every step tagged by Customer
**By:** Claude · **Refs:** T-041, FR-060, AS-2.6, SC-002, NFR-006, [`tracing/recorder.py`](../prototype/backend/app/tracing/recorder.py), [`agents/digest_workflow.py`](../prototype/backend/app/agents/digest_workflow.py)

FR-060 asks for a trace per Digest entry, and NFR-006 asks for one trace ID per request; within one request every recording shares the request's OpenTelemetry trace ID. So a Digest build records one trace, and every entry points to it. `recorder.scope(customer_id=..., customer_code=...)` tags each step recorded inside it (kept in a context variable, so concurrent tasks keep their own tags), and the trace drawer (T-052) shows an entry's steps by filtering on its Customer. An entry's steps are its rule results (one `rule` step per Alert, with the rule text and figures), its `priority_score` step (each Alert's weight × urgency × exposure and the sum), the masking, the "MODEL (MOCK)" call and the schema check. The trace belongs to the RM whose Digest it is, even when their Team Lead's request built it, so the RM can always open it.

### 2026-12-09 · CHOICE · Digest details: concurrent narratives, the Team Lead must name an RM, a blocked narrative leaves the Alerts
**By:** Claude · **Refs:** T-041, FR-014, FR-015, AS-1.4, AS-2.4, [`api/digest.py`](../prototype/backend/app/api/digest.py), [`llm/mock_scripts.py`](../prototype/backend/app/llm/mock_scripts.py)

- The `WriteReasons` executor writes the narratives concurrently. One after another, at the mock's demo delays, an RM's first build of the day would take about 9 s; concurrently it took 1.3 s on the dev stack, and a cached view 0.03 s.
- The Digest date is today in the backend's clock (UTC in the container), behind a `get_today` dependency that tests override with the seed day.
- The Digest agent's prompt carries the Customer and its Alerts as text; the same Alerts go in the request metadata for the mock, whose `digest_narrative` script fills one Jinja2 template per Alert Type plus a combiner (`llm/scripts/digest/`). The reason speaks of the top two Alerts and points to any others; talking points are one per Alert, up to three.
- A narrative that fails its schema check is audited and dropped: the entry keeps its rule-made Alerts and score, with no reason and `narrative_blocked: true`, so nothing the model wrote is shown in part (FR-054) and the order can't depend on it (AS-2.4).
- `rm_id` is required for a Team Lead (400 without it), and an RM naming anyone else is refused and audited, so the UI always says whose Digest it shows. Every view, cached or not, is audited as `digest_viewed`.
- Two first requests at once both build, and the first stored Digest wins (`ON CONFLICT DO NOTHING`, then read back), so everyone sees one Digest and one trace for the day.
- Tests set the mock's delays to zero; the delays have their own unit test.

### 2026-12-09 · MILESTONE · T-041 done: Daily Digest workflow and API
**By:** Claude · **Refs:** T-041

`GET /api/digest` runs the MAF workflow `DetectAlerts` → `WriteReasons` and caches the Digest for the day. Eight acceptance tests cover AS-2.1 (only Customers with Alerts, by Priority Score with the tie-breaks), AS-2.2 (Alerts, figures, a 1–3 sentence reason within 400 characters, 1–3 talking points), AS-2.5 and FR-016 (the no-action count), SC-002 (every Alert Type across the two RMs, every entry with a reason and a trace), AS-2.6 (rule results, the score calculation and the mock model call in the entry's steps), AS-2.4 (a mock that claims its own ranking and tries to add an Alert changes nothing: same Alerts, scores and order, and its invalid narrative is blocked and audited), FR-015 (one build a day, shared with the Team Lead) and AS-1.4. 201 backend tests pass.

### 2026-12-09 · CHOICE · Q&A retrieval runs as the agent's tool, and the tool stops the run below the threshold
**By:** Claude · **Refs:** T-042, FR-022, FR-024, AS-3.4, AS-3.5, [`agents/qa_agent.py`](../prototype/backend/app/agents/qa_agent.py)

The order is FR-022's: the question is screened before any model call (an injection stops there, AS-3.5); the Q&A agent's first model call asks for `search_reference_documents`; the tool runs the hybrid retrieval through the `KnowledgeAdapter`, drops any passage the injection screen flags, and checks the relevance threshold against the best cosine of what's left. Below it, the tool raises a `MiddlewareFailure` subclass, which Microsoft Agent Framework never turns into a tool error for the model to write around: the run aborts, and the user gets "Not found in CBD policy" with the policy owner from the catalogue. So for PQ-12 the trace shows one model call (the search request), the retrieval scores and the failed threshold, and no generated answer (FR-024). The passages go to the model masked, as one JSON tool result.

### 2026-12-09 · CHOICE · A Q&A answer is checked in full before its first token is sent
**By:** Claude · **Refs:** T-042, FR-027, AS-3.2, AS-3.8, FR-061, [`api/qa.py`](../prototype/backend/app/api/qa.py)

- AS-3.8 says an answer whose citations don't check out is not shown, and plan §5.4's sequence verifies before the SSE tokens. So the backend streams the model's output internally, runs the schema check, a new `citation_coverage` output check (an answer has sentences and each one cites, AS-3.2) and citation verification, and only then sends the answer to the UI as `token` events, one word each, followed by `citations`, `followups` and `trace`. A blocked question or answer gets one `error` event (with the guardrail's name and a polite message) and then `trace`. The UI never has to withdraw text.
- The model's answer is a `QaAnswer` (JSON). The UI text is built from its sentences, with each citation marker placed before the closing punctuation ("AED 750,000 [1].").
- The request accepts only `question_id` (extra fields refused with 422, FR-021); an unknown ID is 404. Every question is audited as `question_asked`, with outcome `answered`, `not_found`, `blocked` or `error` (FR-061).
- `GET /qa/passages/{id}` gives the passage with its document's title, version, effective date and status. A passage of a document the user may not see is refused and audited, and a quarantined one is 404.
- The catalogue is split rather than duplicated: `catalogue.yaml` holds the topics, Arabic labels, follow-ups and policy owners, and the English text and expected sources stay in each `PQ-xx.yaml`. The loader fails at start-up if the two disagree.
- The ticket's consistency test already existed: `tests/unit/test_reference_content.py` checks each quote word for word in its section (T-020), and `tests/acceptance/test_retrieval.py` checks every cited section comes back for its question and role (T-023). The new SC-003 test then runs all 14 questions for both roles through the API.

### 2026-12-09 · PROBLEM · Q&A first token measured at about 1.9 s against the 1.5 s target
**By:** Claude · **Refs:** T-042, NFR-003

On the dev stack at the mock's demo delays, the first `token` event arrives when the whole answer is ready: about 1.9 s for PQ-09 when warm, and 4.3 s for the first question after a start, which also loads the embedding model. The response itself starts within 0.1 s. The cause is the choice above (nothing is shown before it is checked) plus two mock calls with a 300 ms first-token delay each. NFR-003 says to measure and report only, so it isn't tuned; T-064 measures p50 and p95 over 10 calls.

### 2026-12-09 · OPEN · The Arabic question labels need a native speaker's review
**By:** Claude · **Refs:** T-042, plan §5.4, [`catalogue.yaml`](../prototype/backend/app/llm/scripts/qa/catalogue.yaml)

I wrote the Arabic labels for the 14 questions and 8 topics myself. They are for the UI only and don't affect any answer. Doesn't block anything.

### 2026-12-09 · MILESTONE · T-042 done: Policy & Product Q&A
**By:** Claude · **Refs:** T-042

`GET /api/qa/questions`, `POST /api/qa/ask` (SSE) and `GET /api/qa/passages/{id}` work. The mock gained its `qa` script. Twelve acceptance tests cover AS-3.1 to AS-3.8, FR-024, FR-026, FR-027, FR-061 for questions, FR-082 (RD-12's planted line never reaches an answer or trace) and SC-003 (all 14 questions for both roles: answers cite exactly their expected sources and quotes, PQ-12 is not found and PQ-13 is blocked). An altered quote, a citation of the Superseded v1 and one of a passage that wasn't retrieved are each blocked and audited. 213 backend tests pass.

### 2026-12-09 · CHOICE · Follow-up extraction is built as three steps and tested at its service seam until T-044
**By:** Claude · **Refs:** T-043, T-044, AS-4.2, AS-4.3, AS-4.7, plan §5.5, §11, [`agents/followup_extract.py`](../prototype/backend/app/agents/followup_extract.py)

T-043 delivers extraction, and `POST /followup` comes with T-044's workflow. So the plan's `GuardInput`, `Extract` and `Normalise` executors are written as three functions (`guard_input`, `extract`, `normalise`) that T-044 wraps as workflow executors, plus `extract_followup`, which runs them in order. The AS-4.2, AS-4.3 and AS-4.7 tests call `extract_followup` inside a recorded trace with a resolved Principal, which is exactly how the workflow will call it, and read the saved trace. What this misses until T-044: the HTTP request, Draft storage and the pause. T-044 adds the HTTP tests. The upload and sample endpoints are tested through the API now.

### 2026-12-09 · CHOICE · How the Follow-up heuristics read notes and dates
**By:** Claude · **Refs:** T-043, FR-032 to FR-035, AS-4.3, [`llm/heuristics.py`](../prototype/backend/app/llm/heuristics.py), [`followup/products.py`](../prototype/backend/app/followup/products.py)

- **Dates:** a phrase pattern finds the due text in a sentence, and `dateparser` resolves it against the meeting date with future dates preferred, so "Thursday" and "next Friday" both mean the next one after the meeting, and "15 Jan" in December is next January. dateparser can't read "end of (this/next) week/month", so there are rules for those; the week ends on Friday, the last UAE working day. A date that falls on a Saturday or Sunday moves to the Monday. A task with no date gets a week after the meeting and is flagged `due_date_from_notes: false`, so the UI can point it out.
- **Sentences:** keyword lexicons sort them into needs, risks, Sales Opportunities (a product named) and tasks (an action said as a commitment, with a date, or as an instruction). A risk sentence is never a need, and a task is never a need or an opportunity.
- **Products:** a keyword map over RD-06 to RD-09: Letters of Credit (RD-06), Bank Guarantees (RD-07), the Working Capital Facility (RD-08), and term loans and overdrafts, which only the Pricing Grid (RD-09) covers. A business credit card links to nothing, since no Reference Document covers one.
- **Email (FR-035):** it lists only customer-facing tasks; anything about a credit assessment, a limit review, risk or internal steps stays out. Tasks are turned around for the reader ("I will send…", "You will share…"), and products get plain names ("a term loan", not "Term loan (SME Pricing Grid)").
- **Sample matching:** the hash is of the RM's original notes, normalised, and goes to the mock in the request metadata, as the Q&A question ID does. The model itself only ever sees the masked notes. `GET /followup/samples` serves the three notes, so the UI offers them from the single source the hashes come from (an addition to plan §7).
- **Upload:** `.txt` or `.vtt`, by file extension, UTF-8, at most 800 × 1024 bytes; a `.vtt` file becomes one "Speaker: text" line per cue. The text comes back for the RM to edit, and nothing is stored. `dateparser` and `python-multipart` were added to the backend's dependencies.

### 2026-12-09 · MILESTONE · T-043 done: Follow-up extraction
**By:** Claude · **Refs:** T-043

MN-1 to MN-3 are in `llm/scripts/followup/` with their scripted Drafts and hashes, the mock gained `followup_extract`, and `POST /api/followup/upload` and `GET /api/followup/samples` work. 29 unit tests cover date resolution, sample matching, product linking, the classifier, the email and `.vtt` conversion. 17 tests at the service seam and the API cover AS-4.2 (each sample's Drafts, with products, risks, due dates worked by hand, the RM as owner and the email to the selected Contact), FR-035 (no risks or internal steps in any email), AS-4.3 (a free-form note gives schema-valid Drafts with resolved dates), AS-4.7 (MN-3's Emirates ID and phone number appear only masked in the trace), injection in notes, and uploads: over 800 KB, the wrong type or encoding, an empty file and no session are all refused. 259 backend tests pass.

### 2026-12-09 · CHOICE · How the Follow-up workflow pauses, resumes and commits
**By:** Claude · **Refs:** T-044, FR-036, FR-042, FR-044, AS-4.6, plan §5.5, §5.7, [`agents/followup_workflow.py`](../prototype/backend/app/agents/followup_workflow.py), [`agents/checkpoints.py`](../prototype/backend/app/agents/checkpoints.py)

- **The run:** `GuardInput → Extract → Normalise → AwaitDecision`, then `Commit` or `Discard` on a conditional edge. `AwaitDecision` stores the Drafts and audits `drafts_created`, then calls MAF's `request_info`. The steps before the pause share the request's live objects (the guardrails, whose mask map must survive from masking to restoring, and the Principal); messages between steps are plain JSON dicts, so checkpoints need no pickled application types except the decision request and answer, which are registered.
- **Checkpoints:** a `CheckpointStorage` over `assistant.workflow_checkpoints`, one per run, keyed by the batch ID as `run_id`. A decision rebuilds the workflow with the deciding RM, loads the run's latest checkpoint and answers its pending request. A real container restart between drafting and approving was checked on the dev stack, as well as the test's fresh app instance.
- **The decision:** taken under a Postgres advisory lock on the batch, so two decisions at once can't both act; the second sees the batch decided and gets 409. Edits are validated per Draft kind (only the listed fields, then the schema) and saved with one `draft_edits` row per changed field and a `draft_edited` audit event. The owner can't be changed, and an email can only be redirected to a Contact of the same Customer.
- **The commit:** `Commit` writes the batch as stored, with the edits, through `CrmAdapter.commit_followup`: Call Report, Tasks and outbox email in one CRM transaction, `ON CONFLICT (batch_id) DO NOTHING` on the Call Report, so a repeat writes nothing. Then the Drafts are marked approved with the RM and time. The reconciler, run at startup, marks pending batches already in the CRM as approved by their owner at the CRM's approval time.
- **Who may:** only an RM starts a Follow-up, since the Drafts' owner must be an RM. A Team Lead reads the team's batches and outbox, and gets 403, audited, on approve or reject.
- **The meeting date** defaults to today through a shared `app/clock.py` dependency, which the Digest now uses too.

### 2026-12-09 · CHOICE · Drafts are stored with personal data restored, unlike plan §5.5's encrypted mask map
**By:** Claude · **Refs:** T-044, FR-050, plan §5.5

Plan §5.5 says to keep the mask map encrypted in the Draft row and restore values only for the owning RM. FR-050 asks for less: values restored only in output shown to an authorised user. The Drafts are readable only by their owner and the owner's Team Lead, who may see the same Customers' Contact details in the CRM; the prototype has no key to encrypt with (`.env` holds no real secrets); and on approval the same values go into the CRM unmasked anyway. So Drafts hold the restored values, and masking applies where FR-050 puts it: everything sent to the model, and the trace (AS-4.7).

### 2026-12-09 · CHOICE · SC-006 reads the write routes from the OpenAPI schema
**By:** Claude · **Refs:** T-044, SC-006, FR-044, [`test_us4_followup.py`](../prototype/backend/tests/acceptance/test_us4_followup.py)

The test lists every POST, PUT, PATCH and DELETE route the API serves and fails if the set differs from its own list, so a new write route has to be judged there. It then calls each one with RM A's pending batch as a signed-out user, RM B and the Team Lead, and checks that the CRM's Call Reports, Tasks and outbox are unchanged and the batch is still pending; only RM A's approval then adds exactly one Call Report, its Tasks and one email. FastAPI 0.166 nests included routers inside `app.routes`, so the list comes from `app.openapi()`, which every route appears in.

### 2026-12-09 · PROBLEM · Follow-up Drafts measured at 2.7 to 3.8 s against the 3 s target
**By:** Claude · **Refs:** T-044, NFR-003

Three warm runs of `POST /api/followup` on the dev stack took 3.8 s (MN-1), 3.6 s (MN-2) and 2.7 s (MN-3). Nearly all of it is the mock streaming the extraction JSON word by word at its demo delay (15 ms a word after a 300 ms first token); the guardrails, database writes and checkpoints take little. NFR-003 says to measure and report only, so it isn't tuned; T-064 measures p50 and p95.

### 2026-12-09 · MILESTONE · T-044 done: Follow-up workflow, Drafts, approval and outbox
**By:** Claude · **Refs:** T-044

`POST /api/followup`, `GET /api/drafts`, `GET /api/drafts/{batch}`, `POST …/approve`, `POST …/reject` and `GET /api/outbox` work, with the MAF workflow pausing in Postgres for the RM. Ten acceptance tests cover FR-030 and FR-040 (pending Drafts, nothing in the CRM), AS-4.4 with FR-041, FR-042 and FR-045 (edits approved into the CRM and outbox, Drafts marked approved with the RM and time, edits recorded), refused edits, AS-4.5 and FR-043, AS-4.6 (a reload and a fresh backend), AS-4.8 (the Team Lead reads but gets 403), Portfolio and Contact checks, an injection in the notes, FR-042 (exactly once, and the reconciler finishing a half-done batch) and SC-006. 269 backend tests pass.

### 2026-12-09 · CHOICE · Knowledge Base details: passage counts, a viewable flag and failures per run
**By:** Claude · **Refs:** T-045, FR-090, AS-6.1 to AS-6.3, FR-083, [`api/kb.py`](../prototype/backend/app/api/kb.py)

- `GET /kb/documents` gives each document's metadata and passage count (quarantined passages included, since they are stored). For an RM, a Restricted Document has only its ID, title and access level, with `viewable: false` and every other field empty; its passages stay refused through `/qa/passages`.
- `GET /kb/ingestion-runs` gives the latest 20 runs, newest first, with the duration and counts, plus each failed document's path and reason from `ingestion_items` (FR-083), so the page can say why a document is missing. Runs hold counts only, so both roles see them.
- Status and access level are returned as stored (`effective`, `restricted`); the UI capitalises them.

### 2026-12-09 · MILESTONE · T-045 done: Knowledge Base API
**By:** Claude · **Refs:** T-045

Five acceptance tests cover AS-6.1 (all 12 documents with metadata matching their source content and passage counts matching the store), AS-6.2 (RD-10 by title only for an RM), AS-6.3 (two runs with their counts, for both roles), a failed document shown with its reason, and the need to sign in. `python scripts/dev.py test`: 274 backend and 2 frontend tests pass; the coverage matrix has a test for every spec ID run 4 delivers.

### 2026-12-09 · MILESTONE · Run 4 reviewed: two Spec findings and four Standards findings, all fixed
**By:** Claude · **Refs:** T-040 to T-045, review of `1dbfdab..e46dd29`

**Spec:**
- FR-035 asks the email for "the meeting summary and the agreed next steps". The heuristic email had the next steps but no summary; it now lists the Customer's needs under "We discussed:", addressed to the reader, never the risks (`7c29e33`).
- FR-042/FR-043: if the process stopped between the CRM commit and marking the Drafts, and the RM decided again before a restart, approving failed (the run's latest checkpoint had already used its pending request) and rejecting would have marked Rejected a batch the CRM holds. A decision now checks the CRM first and finishes such a batch as approved; a reject gets 409. New test (`e46dd29`).

**Standards:**
- The rule for whose Drafts or outbox a list shows was written out twice; it is `AccessPolicy.owners_in_view` now. A function-local import and an untyped RM ID in the Follow-up steps were tidied (`0538380`).
- `MiddlewareFailure` was imported from a private module although the package exports it (`73a6e5c`).
- The heuristic extractor looked each product up twice, once with a type-ignore; it keeps the first lookup (`7c29e33`).
- Plan §7's API table gained the two routes it didn't list, `GET /followup/samples` and `GET /drafts/{batch}`.

Checked and fine: every spec ID on the six tickets' Delivers lines has a test; no agent tool can write (the only tool is the read-only search); the CRM role is insert-only on the three tables the commit writes; user-facing text uses the glossary's terms. 275 backend tests pass.

### 2026-12-09 · MILESTONE · The Reference Document content review is done: looks fine
**By:** user · **Refs:** T-020, closes the OPEN entry "Sample the Reference Document content for plausibility"

The user read the suggested sample: overdraft policy v1 against v2 (`RD-01.yaml`, `RD-02.yaml`), the pricing grid and the restricted pricing exceptions (`RD-09.yaml`, `RD-10.yaml`), the FAQ with its planted line (`RD-12.yaml`), and the scripted answers in `app/llm/scripts/qa/`. Verdict: looks fine, no edits. Ticket 09's last checkbox is ticked. The only OPEN entry left is the Arabic question labels (T-042).

### 2026-12-09 · CHOICE · Frontend tests stub `fetch` per test and render the whole app in memory
**By:** Claude · **Refs:** T-050, FR-131, plan §11

Plan §11 names Vitest and React Testing Library but not the seam. Each test lists the API routes it needs in `src/test/api.ts` (`"POST /auth/login"` → a reply), and a request to an unlisted route fails the test. `src/test/render.tsx` mounts the real route list (`routes` in `app/router.tsx`) in a memory router with a fresh query cache, as `main.tsx` does. That catches what a page does with the API's answers: redirects, messages, which request it makes. It misses drift between the stubbed shapes and the real API; the backend acceptance tests pin those shapes, and each page ticket checks them once against the running stack.

### 2026-12-09 · CHOICE · Any 401 outside /auth/ ends the session in the browser
**By:** Claude · **Refs:** T-050, FR-007, AS-1.1

`api()` calls one registered handler when a request other than `/auth/*` answers 401. `RequireAuth` registers it: it clears the query cache and returns to `/login`, remembering the page to come back to. A `session_expired` code adds "Your session has ended. Sign in again."; `unauthenticated` (never signed in) shows no message. The sign-in page shows its own translated text, never the server's message, so the Arabic page stays Arabic and the wrong-password message is the same whichever part was wrong (AS-1.1b).

### 2026-12-09 · MILESTONE · T-050 done: sign-in page and session handling
**By:** Claude · **Refs:** T-050, US-1, AS-1.1 to AS-1.1d, AS-1.5

Every page but `/login` sits behind `RequireAuth`. The sign-in page has the password form and, when `/auth/config` says quick sign-in is on, the "Sign in as" panel labelled Demo only, listing each identity with their role. The user menu shows who is signed in and signs out. Seven component tests cover AS-1.1, AS-1.1a to AS-1.1d, AS-1.5 and expiry (FR-007). The production image builds and serves the page; the real `/auth/config` and wrong-password answers match the stubs. The sign-in strings' Arabic joins the native-speaker review already OPEN for the question labels.

### 2026-12-09 · CHOICE · Figures keep Latin digits in Arabic; dates follow the interface language
**By:** Claude · **Refs:** T-051, FR-110, FR-111

Amounts, percentages and counts are data, so they read the same in both languages: Latin digits, English grouping, `AED 750,000` (`lib/format.ts`). Dates use the interface language's month names but Latin digits (`ar-AE-u-nu-latn`), so a date and the figures beside it read alike. Generated text (reasons, talking points) and seeded names and headlines sit in `dir="ltr" lang="en"` blocks (AS-7.2). T-056 can revisit this in its RTL pass.

### 2026-12-09 · CHOICE · A Team Lead's chosen RM lives in the address
**By:** Claude · **Refs:** T-051, AS-1.4, FR-015

The backend needs `rm_id` from a Team Lead (400 without it), so the page asks for the first RM in the team until the Team Lead picks another. The choice is `?rm=<id>`, so a reload or a shared link keeps it.

### 2026-12-09 · PROBLEM · Customer News with a neutral tone showed the raw word "neutral"
**By:** Claude · **Refs:** T-051, AS-2.2

The unit tests used only adverse news. Rendering the three real seeded Digests once in a throwaway test (both languages, failing on `NaN`, `undefined` or an untranslated key) found Omar's Low-severity Customer News reading "neutral Jumeirah Green Landscaping…" with no date. `rules.yaml` maps three tones; each now has wording, an unknown one falls back to the neutral wording, and a test covers all three. The throwaway test and its data were deleted.

### 2026-12-09 · MILESTONE · T-051 done: the Daily Digest page
**By:** Claude · **Refs:** T-051, US-2, AS-1.4, AS-2.1, AS-2.2, AS-2.5, FR-016

The ranked list in the API's order, each `DigestEntryCard` with Alert chips coloured by severity, the figures per Alert Type, the reason and talking points (or a note when the reason couldn't be written), and the no-action line. A Team Lead picks the RM. The trace button is drawn only when a handler is passed, which T-052 adds. Seven component tests; the real seeded Digests for both RMs and for the Team Lead render without gaps in English and Arabic.

### 2026-12-09 · CHOICE · From a Digest entry, the trace drawer shows that Customer's steps first
**By:** Claude · **Refs:** T-052, AS-2.6, AS-5.1

A Digest has one trace for the whole build: 42 steps for Aisha's 12 Customers. Every Digest entry carries the same `trace_id`, and the recorder tags each Customer's rule, score, guardrail and model steps with `customer_id` (run 4). Opened from an entry, the drawer shows the steps for that Customer plus those about no single Customer (the Portfolio access checks), 11 of 42 for C-RM1-01, and says how many are hidden, with "Show the whole trace". From Q&A and Follow-up, where a trace is one request, nothing is hidden.

### 2026-12-09 · CHOICE · The dashboard link opens the trace's own page
**By:** Claude · **Refs:** T-052, AS-5.2

The trace ID is the OpenTelemetry root span's ID (plan §5.9), so the drawer links straight to `http://localhost:18888/traces/detail/<trace_id>` rather than the dashboard's front page. The address lives in `lib/telemetry.ts`, shared with the shell's Telemetry link.

### 2026-12-09 · MILESTONE · T-052 done: the trace drawer
**By:** Claude · **Refs:** T-052, AS-5.1, AS-5.2, AS-2.6

`TraceDrawer` is a side sheet (Radix Dialog) over `GET /api/traces/{id}`: the steps in order, each with an icon for its kind, the step name, MOCK on model calls, Passed or Failed on guardrails, its duration, and an expandable section with the input (arguments for a tool, prompt for the model), output (result, response) and remaining detail. Retrieval steps show the excluded counts by reason and a table of passages with fused score, cosine and both ranks. The Digest page opens it from each entry. Five component tests; the real Digest and Q&A traces render without gaps in both languages.

### 2026-12-09 · CHOICE · The Q&A stream is read with fetch, not EventSource
**By:** Claude · **Refs:** T-053, FR-027, plan §8

Plan §8 names "a small `EventSource` wrapper", but `EventSource` only sends GET, and `POST /api/qa/ask` takes the question ID in its body. `lib/sse.ts` posts with `fetch` and splits the response stream into events itself, tolerating frames split across chunks. A failed response goes through the same error path as other requests (`failureOf` in `lib/api.ts`), so a 401 still returns the user to sign-in.

### 2026-12-09 · CHOICE · Citation markers become buttons once the citations event arrives
**By:** Claude · **Refs:** T-053, AS-3.2

The backend verifies the whole answer before streaming it (run 4), then sends the citations after the last token. While the text streams, `[n]` shows as plain text; when the `citations` event arrives, each marker becomes a button that opens the passage (Radix Popover) with the document title, ID, section, version and effective date, fetching the passage text, access-checked, from `/api/qa/passages/{id}` with the quote marked. A Sources list under the answer repeats the same facts. Questions and topics show in Arabic from the catalogue's `label_ar` and `topic_ar`; the answer stays English, left to right (FR-111, AS-7.2).

### 2026-12-09 · PROBLEM · The dev stack still held RD-10's wording from before run 2's change
**By:** Claude · **Refs:** T-053, AS-3.7, FR-084

Clicking all 14 questions through the page against the running stack (a throwaway test pointing the page's requests at `:8080`) passed for Aisha, but the Team Lead's PQ-09 was blocked by `citation_verifier`: no RD-10 passage was retrieved, so its two RD-10 citations couldn't resolve. The dev database's RD-10 had hash `d48ab…` and the old "margin reduction" wording; the file run 2 regenerated has `cc167c…` and "discount", which PQ-09's script quotes. Bootstrap ingests with `--if-empty` (FR-084), so the regenerated documents never reached the dev database; the backend tests ingest fresh and passed. `python scripts/dev.py ingest` found 2 changed and 10 unchanged; after it the Team Lead's PQ-09 cites RD-09 and RD-10 and Aisha's only RD-09. No code change: after pulling changed Reference Documents, run `dev.py ingest` (or `reset`).

### 2026-12-09 · MILESTONE · T-053 done: the Q&A page
**By:** Claude · **Refs:** T-053, US-3, AS-3.1 to AS-3.5, AS-3.8, FR-020, FR-021, FR-026, FR-027

`QuestionPicker` lists the 14 questions under their 8 topics with no text input; `AnswerStream` shows the answer as it arrives, then its citations; follow-up chips ask the linked questions; the not-found answer, a guardrail block and a failed citation check each get their own message, naming the guardrail; the trace opens from every answer. Eight component tests, with streams recorded from the real API, including one fed by hand to see the page mid-answer. Against the running stack, every question clicks through for both roles: answers with 2 or 3 citations whose passages open with the quote marked, follow-ups where the catalogue has them, PQ-12 not found, PQ-13 blocked, and a trace for each.

### 2026-12-09 · CHOICE · Paste, Upload and Dictate all fill one editable notes box
**By:** Claude · **Refs:** T-054, AS-4.1, FR-031, NFR-008

The tabs choose how notes come in; the Meeting Notes box under them is what gets submitted. An upload goes to `/api/followup/upload` and its text replaces the box's (a file over 800 KB is refused before sending); each finished dictated phrase is appended. Either way the RM sees and can correct the text before Create Drafts, as FR-031 asks of dictation. The Dictate tab exists only when the browser has `SpeechRecognition` or `webkitSpeechRecognition` (Chrome and Edge), and listens in English, like everything the assistant reads. The Paste tab offers the three samples (from `/api/followup/samples`), which fill the box with a sample's exact notes.

### 2026-12-09 · CHOICE · Approve sends only the fields the RM changed
**By:** Claude · **Refs:** T-054, AS-4.4, FR-041

The approve endpoint takes `edits: [{draft_id, changes}]` and records each as a `DraftEdit` (run 4). The editor keeps the RM's changes apart from the Drafts and sends only fields whose value differs, so the audit shows what the RM actually changed. Lists (needs, risks) are edited one per line; a Sales Opportunity's description is edited in place and the list is sent whole. Reject asks for confirmation first, since it can't be undone. Once decided, or for anyone who can't decide (a Team Lead), every field is read-only and the buttons are gone; a Team Lead also isn't offered a new run, since the backend refuses one (403).

### 2026-12-09 · OPEN · Dictation needs checking by hand in Chrome
**By:** Claude · **Refs:** T-054, AS-4.1, NFR-008

Dictation is tested with a stand-in for `webkitSpeechRecognition`. Someone with Chrome and a microphone should check it once: the steps are under Comments in ticket 28. Not blocking; T-066 repeats the check.

### 2026-12-09 · MILESTONE · T-054 done: Follow-up, Drafts and Outbox pages
**By:** Claude · **Refs:** T-054, US-4, AS-4.1, AS-4.2, AS-4.4 to AS-4.6, AS-4.8, FR-045, NFR-008

Follow-up (`/follow-up`): Customer, Contacts who attended, meeting date, `NotesInput`. Drafts (`/drafts`): pending, approved or rejected batches, the Team Lead's by RM. Review (`/drafts/:id`): `DraftEditor` with Approve, Reject and the trace. Outbox (`/outbox`): recipient, subject, body and approval time. Thirteen component tests. Through the page against the running stack: MN-1 for Gulf Pearl Foodstuff Trading, subject edited, approved; the CRM got 1 Call Report, 2 Tasks and the email with the edited subject, and the Outbox page shows it. MN-2 for Desert Falcon Logistics, rejected; the CRM got nothing and the 4 Drafts are marked rejected.

### 2026-12-09 · MILESTONE · T-055 done: the Knowledge Base page
**By:** Claude · **Refs:** T-055, US-6, AS-6.1 to AS-6.3

A table of Reference Documents (ID, title, type, format, version, effective date, status, access level, passage count; Superseded versions greyed) and one of ingestion runs (start, duration, added, changed, unchanged, failed, quarantined, with each failed document and its reason). For an RM, a Restricted Document shows its ID, title and a Restricted badge, with "Not viewable for your role" across the detail columns, since the API returns nothing more. Every page now exists, so the placeholder page is gone. Four component tests on responses recorded for each role; against the live stack the page matches the API row by row for both (12 documents each; RD-10 hidden from the RM only).

### 2026-12-09 · CHOICE · "Fully translated" is checked by rendering each page in Arabic
**By:** Claude · **Refs:** T-056, AS-7.1, AS-7.2, FR-110, FR-111

`test/language.ts` walks the rendered page and flags Latin words in any text, `aria-label`, `title` or `placeholder` that isn't marked as English data. Data is marked three ways: generated text and document content sit in `dir="ltr" lang="en"` blocks (AS-7.2), seeded values in pickers and names carry `translate="no"` (the HTML attribute for content not to translate), and a test may list seeded names a translated sentence quotes. MOCK and AED are kept as they are. Every page, the trace drawer and a citation popover pass in Arabic. A test also checks that `ar.json` and `en.json` have the same keys, with Arabic's extra plural forms folded together. The check found English left in the trace drawer's labels and the talking points' name, and seeded text (a product label, the notes' due-date phrase, an email address) unmarked inside Arabic sentences; all fixed.

### 2026-12-09 · PROBLEM · Closing the trace drawer lost the keyboard user's place
**By:** Claude · **Refs:** T-056, NFR-009

The keyboard-only test found focus going to `<body>` when the drawer closed: Radix returns focus to its own trigger, and the drawer is opened from buttons outside it. The drawer now remembers what had focus when it opened and returns there on close. Citation popovers use Radix's trigger and already did.

### 2026-12-09 · CHOICE · Radix gets the reading direction from a provider
**By:** Claude · **Refs:** T-056, FR-110, AS-7.1

`<html dir>` lays the page out, but Radix menus, tabs and popovers read direction from their own context (arrow-key order, alignment). `app/AppProviders.tsx` wraps the app, and the test renders, in `Direction.Provider` bound to the interface language. shadcn's dropdown used physical `pl-`, `left-` and `ml-` classes; they are logical now (its slide animations stay tied to Radix's physical `side`).

### 2026-12-09 · MILESTONE · T-056 done: Arabic, right-to-left layout and accessibility pass
**By:** Claude · **Refs:** T-056, FR-110, FR-111, AS-7.1 to AS-7.3, NFR-009

Arabic covers every page; generated content stays English, left to right; the choice survives a reload, and English is the default (tested by re-importing the i18n module). Keyboard: a skip link first, then sign-in, the Digest trace (focus back to its button on close), Q&A with a citation, and Follow-up to approval, all by Tab, Enter, Space, arrows and Escape. Every focusable element gets a visible 2px outline in the theme's ring colour unless it draws its own ring. Theme text colours meet AA: the closest pair is citation markers at 5.14:1. Fourteen tests, all also passing in the test container. The new Arabic strings join the native-speaker review already OPEN; seeing the mirrored layout with one's own eyes is part of T-066.

### 2026-12-09 · MILESTONE · T-057 done: frontend component tests
**By:** Claude · **Refs:** T-057, FR-131

Nine tests render the four FR-131 components on their own. `DigestEntryCard`: severity colours, figures, the reason and talking points left to right, and a trace button only when a page wires one. `CitationPopover`: the quote at once, then the passage with the quote marked, or unmarked if the passage no longer contains it. `DraftEditor`: only changed fields go to approval, a field changed back is dropped, list fields drop blank lines, read-only lets nothing change. `LanguageSwitch`: labelled in the language it switches to; switches language, direction and the stored choice, and back. The T-007 placeholder harness test is gone: these cover what it proved. `python scripts/dev.py test`: 275 backend and 63 frontend tests pass. The coverage matrix lists FR-131 covered; it also showed FR-111 unnamed by any test, fixed next.

### 2026-12-09 · OPEN · The frontend's API types are written by hand, not generated as plan §7 says
**By:** Claude · **Refs:** T-050 to T-055, plan §7

Plan §7: "FastAPI serves its OpenAPI schema at `/api/docs`, which the frontend's typed client is generated from." In the schema, 16 of the 23 routes have no response model (the Digest, Q&A, Follow-up, Drafts, Outbox and Knowledge Base routes return plain dicts), so a generated client would type them as `unknown`. The types in `src/lib/*.ts` are written by hand instead, and each page ticket checked them once against the running stack. Following the plan means adding response models to those 16 routes (run 4's backend) and generating `src/lib/api-types.ts` from the schema, so a backend change that breaks the frontend fails the typecheck. Decision for the user: do that as its own change, or amend plan §7 to the hand-written types.

### 2026-12-09 · MILESTONE · Run 5 reviewed: one Spec finding and five Standards findings; five fixed, one open
**By:** Claude · **Refs:** T-050 to T-057, review of `96c07b3..7311503`

**Spec:**
- AS-4.4 asks that Drafts be marked Approved "with my identity and a timestamp". The review page said when, not who; it now names who approved or rejected (`409915e`).
- FR-111, on T-056's Delivers line, was proved by the Arabic tests but named by none; the coverage matrix showed it missing. Named (`a36d1aa`).

**Standards:**
- Glossary: facility kinds read "Working capital facility" and "Trade finance line"; **Facility** is the term, and "credit line" is to be avoided. Now "Working capital Facility" and "Trade finance Facility", with a test (`f59fc43`).
- Duplicated Code: the Team Lead's RM picker was written out on the Digest, Drafts and Outbox pages; it is `RmPicker` with `useChosenRm` now. The Drafts list imported its status colours from the review page; both use `DraftStatusBadge` (`6130234`).
- The dictation hook assigned a ref during render, the trace drawer closed through a comma expression, and the two date formatters repeated their locale (`7311503`).
- Plan §7's generated API client isn't done: logged OPEN above, for the user to decide.

Checked and fine: every page uses the plan §8 components by name; layout uses logical classes only; no page writes anything except through Approve; the synthetic-data badge is on every screen. `python scripts/dev.py test` before the review: 275 backend and 63 frontend tests; after the fixes, 63 frontend tests pass and the typecheck is clean.

### 2026-12-09 · DECISION · Restricted Documents are not listed on the Knowledge Base page, for any role
**By:** user · **Refs:** ticket 40, AS-6.1, AS-6.2, FR-004, AS-3.7

The user asked that Restricted Documents not be visible in the UI, and chose to hide them from everyone, the Team Lead included, over hiding them from RMs only. Spec AS-6.1 and AS-6.2 are amended (`876ea81`). Retrieval is unchanged: the Team Lead's PQ-09 answer still cites RD-10, and RM traces still count restricted passages excluded. The user also chose to have change requests committed straight to `main` rather than on a branch with a PR.

### 2026-12-09 · CHOICE · The page filters Restricted Documents; the API keeps listing them
**By:** Claude · **Refs:** ticket 40, AS-6.2, plan §7

AS-6.2 now describes what the page shows, so the filter is in the page. `/api/kb/documents` keeps its answer (an RM gets RD-10 by title only, the Team Lead in full), which the backend test pinning it, renamed after FR-004, still checks. Moving the filter to the API would make the Team Lead's view of RD-10 unreachable anywhere; the page change keeps that open if the user wants it later. The page lost its not-viewable cells and Restricted badge, and the two strings for them.

### 2026-12-09 · MILESTONE · Ticket 40 done: Restricted Documents hidden from the Knowledge Base page
**By:** Claude · **Refs:** ticket 40, AS-6.1, AS-6.2

Both roles' Knowledge Base pages list every document except RD-10, with no sign of it. 63 frontend tests and the backend Knowledge Base and Q&A acceptance tests pass.

### 2026-12-09 · DECISION · Q&A becomes a chat; the business logic stays as it is
**By:** user · **Refs:** ticket 41, AS-3.1, FR-020, FR-021

The user asked for a chat-style Q&A page: choosing a topic is the first step of the chat, then that topic's questions, with the answers fitted into the chat window. Only the page changes: the catalogue, the `/api/qa/ask` stream, answers, citations, refusals, blocks and traces are untouched. Spec AS-3.1 and FR-020 and plan §8 are amended (`876ea81`). Replies are still chosen from the offered options, so there is still no free-text input (FR-021).

### 2026-12-09 · DECISION · The Team Lead role keeps its name
**By:** user · **Refs:** GLOSSARY.md (Team Lead)

The user asked mid-change to rename the Team Lead role to Admin, then, asked how far the rename should go and whether Admin's powers change, chose to skip it. Nothing was changed; the glossary still lists "admin" under Avoid for this role.

### 2026-12-09 · CHOICE · How the chat offers its replies and keeps its place
**By:** Claude · **Refs:** ticket 41, AS-3.1, AS-3.3, FR-026, NFR-009

The RM's choices are the chat's state: a topic, "Change topic" or a question, each shown as the RM's message with the assistant's reply. The quick replies under the conversation are only for the latest step: topics; a topic's questions; after an answer, its follow-ups, the topic's other questions ("More about …") and Change topic. None are offered while an answer streams, so a reply can't cut an answer off. Each answer is kept in the conversation as it finished, with its own citations, sources and trace button. The button just chosen disappears, so focus moves to the first new reply, but only if focus was lost, so a keyboard user reading a citation isn't pulled away when the answer finishes. The conversation is a `role="log"` region, and each message says who sent it for screen readers. The new Arabic strings join the native-speaker review already OPEN.

### 2026-12-09 · MILESTONE · Ticket 41 done: chat-style Q&A
**By:** Claude · **Refs:** ticket 41, AS-3.1, FR-020

`QaChat` replaces `QuestionPicker`. The Q&A, Arabic and keyboard tests were rewritten for the chat, and a test now walks every topic: all 14 questions are offered. All 14 were also asked through the chat against the running stack as an RM and as the Team Lead, with the same answers, citations, follow-ups, not-found and block as before; the Team Lead's PQ-09 still cites RD-10. 63 frontend tests pass, locally and in the test container; the running frontend is rebuilt.

### 2026-12-09 · CHOICE · The eval names passages by document and section, and runs paraphrases without the model
**By:** Claude · **Refs:** T-060, FR-132, SC-004, plan §11

- **Passage labels:** passage IDs are UUIDs that change on re-ingestion, so `eval_set.yaml` names each expected passage as "RD-02 § 3. Overdraft limits". Every section is one passage, so the name is exact. Labels were written by hand from `docgen/content`, not derived from the Q&A scripts, and may differ by role: for PQ-09 and its paraphrase the Team Lead must reach RD-10 § 2 and an RM must not, so role filtering is measured both ways.
- **What runs:** each of the 21 items (14 predefined questions, 7 paraphrases) as an RM and as the Team Lead, 42 runs. Predefined questions go through `answer_question`, the same pipeline as the Q&A page; the top 5 is the same retrieval called directly. Paraphrases have no mock script, so they go through the input screen, retrieval and the relevance threshold, which is what decides answer, refuse or block.
- **Metrics:** hit rate counts an answerable run as a hit when any expected passage is in its top 5. Citation faithfulness counts citations, not answers, using the citation verifier's own count of unresolved ones. "Correct refusals" is every run answered, refused or blocked as labelled, so a wrongly refused answerable question fails it too (T-061's "every answerable item is answered"). Leaks count restricted passages in an RM's top 5 or citations.
- **The job** migrates, seeds once and ingests changed documents before it runs, so it works on a fresh database as in CI and measures the documents in the image. Each run adds an ingestion run row with no changes. `--min-similarity` evaluates another relevance threshold without editing `.env`, for T-061.
- **Compose:** the `eval` service uses an entrypoint, so the wrapper's arguments reach the job, and mounts `prototype/backend/eval`, so `report.json` lands in the repo (gitignored) and the eval set can be edited without a rebuild. The framework logs each threshold stop as a failed tool call; the job quiets that logger.

### 2026-12-09 · PROBLEM · The eval's first run: P-05 is refused for an RM at the 0.50 threshold
**By:** Claude · **Refs:** T-060, T-061, FR-024, SC-004

"Can the margin be reduced for a loyal Customer?", a paraphrase of PQ-09, scores 0.49 as an RM (RD-10 isn't in reach, and RD-09's discount section scores lower) and gets "not found", although RD-09 § 4 answers it. Every other metric meets SC-004: hit rate 1.0, faithfulness 1.0, no leaks. This is the risk logged when the threshold was raised to 0.50; T-061 calibrates it. Lowered to 0.30 on purpose, the cryptocurrency paraphrase P-06 (0.46) is answered instead of refused, and the eval fails with exit 1. PQ-12 itself is still refused at 0.30, because its mock script refuses as well.

### 2026-12-09 · MILESTONE · T-060 done: the eval harness
**By:** Claude · **Refs:** T-060, FR-132, SC-004

`make eval` runs 42 runs in a few seconds, prints the four SC-004 metrics with their thresholds and every miss, saves the result to `assistant.eval_runs` and `eval/report.json`, and exits 1 below a threshold. Six unit tests score hand-worked runs; three acceptance tests check the eval set's shape, the recording and the failure when the threshold is lowered.

### 2026-12-09 · CHOICE · The relevance threshold is 0.475, with about 0.01 of margin each side
**By:** Claude · **Refs:** T-061, FR-024, FR-053, SC-004

The eval's best similarities, over 42 runs: the runs that must be refused score 0.453 (PQ-12) and 0.464 (P-06, its paraphrase), for both roles; the lowest that must be answered score 0.490 (P-05 as an RM), 0.541 (P-05 as the Team Lead) and 0.566 (PQ-09 as an RM). Anything strictly between 0.464 and 0.490 separates them; 0.475 sits near the middle, 0.011 above the highest refusal and 0.015 below the lowest answer. At 0.475 `make eval` passes SC-004: hit rate 1.0, citation faithfulness 1.0, correct refusals 1.0, no restricted leaks.

Changed: the default in `config.py`, `.env.example`, plan §5.4 and §9.3, the local `.env`, and the threshold's unit test, which now checks the two closest scores. This resolves the PROBLEM above (P-05 refused at 0.50).

Limits, for the presentation: the gap is 0.026 wide, and the threshold is fitted to the same 21 items that measure it, so a new paraphrase may well land on the wrong side. The small multilingual embedding model separates on- and off-topic questions weakly. In a production design the refusal would not rest on one cosine cut-off: a stronger embedding model, a lexical-match requirement, and the model's own refusal (which already catches PQ-12 below the threshold) would back it up, and the eval set would grow with real RM questions.

### 2026-12-09 · MILESTONE · T-061 done: relevance threshold calibrated
**By:** Claude · **Refs:** T-061, FR-024, FR-053, SC-004

`QA_MIN_SIMILARITY=0.475`. SC-004 passes; an acceptance test asserts it at the default threshold. The running backend was restarted with the new value.

### 2026-12-09 · PROBLEM · The coverage matrix missed titles of Vitest table tests
**By:** Claude · **Refs:** T-062, FR-130, AS-6.2

AS-6.2 showed as missing although the Knowledge Base page tests name it: ticket 40 wrote them as `it.each([...])("AS-6.2: %s sees …")`, and the matrix only read `it("…")`. It now reads the title after a table's closing `)(` too, with a unit test.

### 2026-12-09 · CHOICE · Coverage is a test, and the requirements still owed are listed with their ticket
**By:** Claude · **Refs:** T-062, FR-130, SC-005

`test_requirement_coverage.py` builds the matrix from the spec and every backend and frontend test name, and fails if any ID is missing. The test container now mounts `specs/` and the frontend's `src/` read-only for it (with the Compose file, Makefile and scripts it already had). Requirements that a later ticket of this run delivers are listed in `AWAITING` with that ticket: FR-142 (T-064), NFR-003 and NFR-004 (T-063), SC-001 (T-065). Each must still be missing, so the ticket that covers it has to remove its entry, and the list is empty when the run ends. That is in place of `coverage_matrix.py --strict`, which would fail `make test` until then. The manual checks are AS-4.1c (dictation), AS-8.5 and now SC-007 (the offline demo), all in T-066.

### 2026-12-09 · MILESTONE · T-062 done: acceptance tests completed, coverage enforced
**By:** Claude · **Refs:** T-062, FR-130, SC-005, AS-8.3, AS-8.4, NFR-001

New tests:
- **AS-8.3:** the test command builds and runs both suites in their containers, then prints the matrix (through the wrapper's dry run).
- **AS-8.4:** the eval command runs the eval job, and the eval prints each metric against its SC-004 threshold.
- **NFR-001 (backend):** the embedding model is in the image and used with the Hugging Face hub off.
- **NFR-001 (frontend):** the frontend names no URL outside this machine. Checked to fail on a planted CDN URL.

`make test`: 293 backend and 64 frontend tests pass. The matrix shows 131 covered, 3 manual and 4 awaiting their tickets.

### 2026-12-09 · CHOICE · How `make timings` measures, without touching the user's data
**By:** Claude · **Refs:** T-063, NFR-003, NFR-004, plan §12

- **Warm up:** `down`, then `up --build` timed until `/api/health` answers through the frontend's nginx.
- **Cold up (`--cold`, opt-in, slow):** the usual stack stops, and a separate Compose project (`rm-assistant-timings`) is built with `--no-cache --pull` and started on fresh volumes, timed the same way, then removed with its volumes. The user's databases are never touched. What it can't reproduce is a machine that has never pulled the base images, and the uv and pnpm download caches (BuildKit cache mounts) also survive `--no-cache`. So it measures the builds and the first bootstrap, not the downloads; the report says so.
- **Latency:** 10 calls each, through the frontend on `:8080`, judged on p95 (nearest rank, so with 10 calls p95 is the slowest).
  - **Digest:** Aisha's cached Digest for today is deleted first. It is only a cache, rebuilt the same way, so the first call times a real build, reported with no target; the 10 calls after it are the loads NFR-003 times.
  - **Q&A:** time to the first `token` event, over PQ-01 to PQ-11 and PQ-14.
  - **Follow-up:** the three sample notes in turn, as rm.omar (not Aisha, the demo persona), each batch rejected at once, so nothing reaches the CRM (FR-044). Omar's Drafts list gains rejected batches.
- The arithmetic and the report are unit-tested; the measuring needs the running stack and is run by hand.

### 2026-12-09 · PROBLEM · Timings: Q&A first token and Follow-up Drafts miss their targets
**By:** Claude · **Refs:** T-063, NFR-003, NFR-004

`make timings --cold` on the development laptop (Docker Desktop on Windows 11), 2026-12-09:

| Measure | Result | Target |
|---|---|---|
| Cold up (builds without cache, fresh volumes) | 82.0 s | ≤ 900 s ✓ |
| Warm up | 20.0 s | ≤ 120 s ✓ |
| Digest, first build | 1.35 s | none |
| Digest, 10 loads | p50 0.04 s, p95 0.08 s | ≤ 2 s ✓ |
| Q&A first token, 10 calls | p50 2.63 s, p95 4.96 s | ≤ 1.5 s ✗ |
| Follow-up Drafts, 10 calls | p50 3.59 s, p95 4.02 s | ≤ 3 s ✗ |

An earlier run without `--cold` gave the same picture (warm up 28.9 s; Q&A p50 2.61 s, p95 5.24 s; Drafts p50 3.58 s, p95 4.00 s).
- **Q&A:** the first token waits for the whole answer, because every answer is checked before any of it is sent (logged in T-042). Most of the wait is the mock's demo delay (`MOCK_FIRST_TOKEN_MS=300`, `MOCK_TOKEN_DELAY_MS=15` per word, for the tool call and then the answer). The p95 is the first question after a start, which also loads the embedding model.
- **Drafts:** the mock streams the extraction JSON word by word at the same delay.

As planned, nothing is tuned (plan §12). The levers, if wanted: lower the two mock delays, which are demo pacing rather than work; warm the embedding model at start-up; stream an answer's sentences as each passes its checks.

### 2026-12-09 · MILESTONE · T-063 done: timings measured and reported
**By:** Claude · **Refs:** T-063, NFR-003, NFR-004

`make timings` (and `--cold`, `--calls N`) prints each measure against its target. Both start-up times and the Digest are well inside their targets; the two misses are logged above. NFR-003 and NFR-004 are now covered in the matrix.

### 2026-12-09 · CHOICE · The README is checked against the code, and the demo script against the seeded data
**By:** Claude · **Refs:** T-065, SC-001, NFR-007

The README now has the prerequisites, the one-command start in its three forms, the URLs, the three seeded people with the demo password and the quick sign-in switch, every command, a 10-minute demo script (US-1 to US-7 in order), the checks, the offline check steps, and plan §14's production differences. The demo script names what the seeded data shows on 2026-12-09: Al Noor Building Materials Trading first in Aisha's Digest, and Gulf Pearl Foodstuff Trading for the MN-1 sample.

Two claims in the first draft were wrong and were corrected before commit: uploads take `.txt` and `.vtt`, not `.docx`, and the approver is shown on the Draft review page, not in the Outbox.

`tests/unit/test_readme.py` (SC-001) fails if the README drops a wrapper command, a URL, the default password or a seeded person, so it can't drift from `dev.py`, `.env.example` and the seed. The test container mounts `README.md` and `.env.example` read-only for it. With SC-001 named, the coverage test's AWAITING list is empty: every requirement is covered by a test or listed as manual.

### 2026-12-09 · MILESTONE · T-065 done: README and demo script
**By:** Claude · **Refs:** T-065, SC-001, NFR-007

From a fresh copy, the README's `up` reached a healthy app in 82 s, on fresh volumes with images rebuilt without the build cache. A literal fresh clone, with and without the network, is the user's check in T-066.

### 2026-12-09 · CHOICE · CI builds through Bake with the Actions cache, and keeps the reports
**By:** Claude · **Refs:** T-064, FR-142, plan §13

`.github/workflows/ci.yml` runs on every push and pull request, read-only, in one job:
1. Check out.
2. Set up Buildx.
3. Build `tests-backend`, `tests-frontend` and `eval` with `docker/bake-action`, which reads the Compose file directly (targets, tags and the `docgen` context) and keeps layers in the GitHub Actions cache.
4. Run `make test`, then `make eval`, each through `tee` with `pipefail`, so a failure still fails the job.
5. Upload `test-report.txt`, `eval-report.txt` and `eval/report.json` even when a step fails.
6. Run `make down`.

The eval job runs as the image's user (uid 10001) and writes into the checkout, so the workflow opens that folder for writing first. A newer push to the same branch cancels a run still in progress.

actionlint (`rhysd/actionlint` in Docker) reports nothing. `tests/unit/test_ci_workflow.py` (FR-142) pins the triggers, the order build, test, eval, the `pipefail`, and the always-on upload; the test container mounts `.github` read-only for it.

### 2026-12-09 · PROBLEM · The first CI run was cancelled, and the actions targeted Node 20
**By:** Claude · **Refs:** T-064, FR-142

- **Cancelled:** run 48390525476 (`d853087`) was cancelled by the workflow's own concurrency rule when T-065 was pushed two minutes later. Its image build had passed.
- **Passed:** run 48391028186 (`3cc9569`) passed in 5m 37s: 302 backend tests and the frontend tests, the coverage matrix at 135 covered, 3 manual and 0 missing, and the eval passing SC-004 at 0.475. The reports artifact holds all three files.
- **Node 20:** GitHub warned that `checkout@v4`, `upload-artifact@v4`, `setup-buildx-action@v3` and `bake-action@v6` target the deprecated Node 20. They are now `checkout@v7`, `upload-artifact@v7`, `setup-buildx-action@v4` and `bake-action@v7`, the latest majors on 2026-12-09. bake-action v7's inputs (`source`, `files`, `targets`, `load`, `set`) are unchanged.

### 2026-12-09 · MILESTONE · T-064 done: CI workflow
**By:** Claude · **Refs:** T-064, FR-142

CI is active on `origin` and green. FR-142 is covered.

### 2026-12-10 · MILESTONE · Run 6 reviewed: no Spec findings, five Standards findings, four fixed
**By:** Claude · **Refs:** T-060 to T-065, review of `cc75d09..af0b7a1`

**Spec:** for tickets 32 to 37, every acceptance criterion and every ID on their Delivers lines is met and tested. The two deviations from the plan were already logged as CHOICEs: eval labels name document and section rather than passage IDs, and CI builds with Bake rather than `compose build`.

**Standards:**
- **Commit type:** `docs/agents/commits.md` gives `test` for "Tests or the eval harness only", and T-060 was committed as `feat(T-060)`. History isn't rewritten, so this is recorded here only.
- **Duplicated Code:** T-060's test made a third copy of the `ingested` fixture; it now lives in `tests/acceptance/conftest.py` (`91a922a`).
- **Data Clumps:** `run_item` took the databases, settings, chat client and Restricted Documents together; they are one `Pipeline` now.
- **Duplicated Code:** `report.json` listed every `ItemRun` field by hand; it uses `asdict` now (`4a6728c`).
- **Speculative Generality:** `evaluate(eval_set=…)` and `timings --calls N` were options nothing used, and are gone (`4a6728c`, `af0b7a1`). The T-063 MILESTONE above still mentions `--calls`.

After the fixes, `make test` passes (302 backend and 64 frontend tests; coverage 135 covered, 3 manual, 0 missing) and `make eval` passes SC-004.

### 2026-12-10 · MILESTONE · T-066: Claude ran the manual checks it can do, in Chrome
**By:** Claude · **Refs:** T-066, SC-001, SC-002, SC-003, SC-006, SC-007, US-1 to US-7

The user asked Claude to run the T-066 checklist with Claude in Chrome.

**Fresh clone (SC-001):** a fresh clone of `origin/main` (`a7bdcef`), with no `.env`, ran `python scripts/dev.py up` under its own Compose project with empty volumes. It was healthy in 36 s: four databases migrated, 24 Customers seeded and 12 documents ingested. A second `up` skipped seeding and ingestion. Afterwards the throwaway project was removed with `down -v`, and the user's own stack and data were untouched.

**Demo script, online (SC-002, SC-003, SC-006):** these passed, in Chrome, against the fresh clone:
- **Sign-in:** a wrong password gets the generic error. The badge shows on every page.
- **Digest:**
  - Aisha's Digest is ranked as the README says: Al Noor Building Materials Trading is first, with an Overdraft Limit Breach and a KYC Review Due.
  - The trace drawer shows that Customer's steps, and its dashboard link opens the same trace ID.
  - The Team Lead can switch between Aisha and Omar.
- **Q&A chat:**
  - Overdrafts: the answer streams in with [1] to [3], all citing RD-02 v2.0, and the citation popover highlights the quote.
  - Follow-up questions and Change topic both work.
  - The cryptocurrency question gives "Not found in CBD policy" and names the owner, SME Credit Risk. The injection question is blocked by `injection_screen`.
  - The pricing discount answer cites only RD-09 for Aisha, and RD-09 plus RD-10 for Layla.
- **Follow-up:**
  - MN-1 for Gulf Pearl Foodstuff Trading drafts a Call Report, two Tasks and an email. "By Thursday" from Thursday 10 December resolves to 17 December, and the risks stay out of the email.
  - An edited Task was kept, and Approve named the approver and the time. The email is in the Outbox.
  - MN-2 for Desert Falcon Logistics was rejected through the in-page confirmation, and the Outbox still held one email.
- **Knowledge Base:** RD-10 is listed for neither role, and the ingestion run is shown.

**Offline readiness (SC-007, NFR-001):** a proxy check only. Every resource the app and the telemetry dashboard loaded came from localhost, and the fonts in use were the bundled Inter and Noto Sans Arabic. The check with the network actually disconnected is still the user's, because disconnecting would also cut Claude's own session.

**Arabic (US-7):**
- `dir=rtl` and `lang=ar` hold on every page and survive a full page load.
- In the chat, the user's messages are on the left and the assistant's on the right. Answers, citations, Customer names and Draft text stay English, left to right.
- The trace drawer opens on the left, and Escape returns focus to its button.
- The Arabic wording still awaits a native speaker.

**Dictation (AS-4.1c):** the Dictate tab is offered in Chrome. Speaking into it is still the user's check.

### 2026-12-10 · PROBLEM · The business date is UTC, so the Digest runs a day behind Dubai until 04:00
**By:** Claude · **Refs:** T-066, FR-010, FR-030, NFR-007

**Seen at 00:24 Dubai time (UTC+4):** the Digest was dated 9 December, the seed was stamped 2026-12-09, and Drafts and the Outbox showed "10 December 2026 at 00:24".

**Cause:**
- `app/clock.py` returns `datetime.now(UTC).date()`, and `jobs/seed.py`, `refresh.py` and `bootstrap.py` call `date.today()` in a container that runs on UTC.
- The Follow-up form's default meeting date comes from the browser, so between 00:00 and 04:00 it is a day ahead of what the backend calls today.
- Day counts in the Alerts ("in 20 days") and the seed's freshness warning shift by the same day.

**Not fixed:** changing it is a change request for the user. The likely fix is one business time zone (`Asia/Dubai`) used by `get_today` and the jobs.

### 2026-12-10 · PROBLEM · Small content and wording issues seen during the checks
**By:** Claude · **Refs:** T-066

None of these blocks the demo:
- **MN-1:** the sample notes say the RM met "Rania (finance manager)", but Gulf Pearl Foodstuff Trading's seeded Contacts are Ahmed Nasser (Owner) and Saeed Al Suwaidi (Finance manager), so the attendee the notes name can't be ticked.
- **Email domains:** Contact email domains are cut at 24 characters (`gulfpearlfoodstufftradin.example`).
- **Not found answer:** the title "Not found in CBD policy" is repeated at the start of its own text.
- **Arabic Knowledge Base:** the document type column (Policy, Product Sheet, Pricing…) is not translated.

### 2026-12-10 · DECISION · The Q&A chat becomes a half-width page and a corner widget on every other page
**By:** User · **Refs:** ticket 47, AS-3.1, FR-020

The user asked for a smaller chat with a button in the bottom-right corner that opens it. They chose:
- **Every other page:** the button opens a widget. No info block is needed.
- **The Q&A page:** a page variant of the chat, half the page width and centred, also with no info block.

Spec AS-3.1 and FR-020 and plan §8 were amended. Business logic is unchanged.

### 2026-12-10 · CHOICE · One conversation shared by the page and the widget, with the widget fetching only once opened
**By:** Claude · **Refs:** ticket 47, FR-020, FR-110

**Shared conversation:** `QaConversationProvider` in the app shell holds the chosen steps and the live answer stream. The Q&A page and the widget show the same conversation, and an answer keeps streaming while the RM moves between pages. A full page reload starts a new conversation, as before.

**Widget (`QaWidget`):**
- It isn't rendered on `/qa`, and it fetches the catalogue only once first opened.
- It is a non-modal dialog, 26rem wide and at most 60% of the window high, and its suggested replies scroll.
- Logical `end-*` utilities put it bottom-right in English and bottom-left in Arabic.
- Opening it moves focus to the first suggested reply; closing it returns focus to the button.

**Q&A page:** the page variant is `lg:w-1/2`, centred, and full width on narrow screens.

### 2026-12-10 · PROBLEM · Frontend tests time out under parallel load, and a stray Prettier run
**By:** Claude · **Refs:** ticket 47

**Timeouts:** the full local Vitest run failed three or four long tests (AS-2.1, AS-3.1, AS-4.1) with timeouts while two Docker stacks were running. AS-4.1 fails the same way without this change, and all of them pass alone or with `--maxWorkers=2` (67 of 67). This is load, not a regression. CI and the test container are the reference.

**Prettier:** an `npx prettier` call downloaded Prettier, which this repo doesn't use, and rewrapped five files to 80 columns. The two files it touched but I hadn't edited were restored from git, and my own edits were reapplied in the repo's style.

### 2026-12-10 · MILESTONE · Ticket 47 done: chat widget and compact Q&A page
**By:** Claude · **Refs:** ticket 47, AS-3.1, FR-020

`src/__tests__/qa-widget.test.tsx` covers the three criteria. In Chrome, the widget answered with citations on the Digest page, the Q&A page continued its conversation, and in Arabic the widget sat bottom-left.

### 2026-12-10 · MILESTONE · Ticket 42 done: the business date is Dubai's
**By:** Claude · **Refs:** ticket 42, FR-010, FR-030

**Change:** `app/clock.py` now has `business_today(settings)`, the date in `BUSINESS_TIMEZONE` (default `Asia/Dubai`, also in `.env.example`). `get_today` and the seed, refresh and bootstrap jobs use it, and timestamps stay in UTC. The backend image already has the time zone data, so this works offline.

**Tests:** `tests/unit/test_clock.py` covers 23:59, midnight and 01:00 in Dubai, plus the setting, and an acceptance test checks that the jobs seed with Dubai's date at 21:00 UTC. 37 related tests pass.

**Not done:** the browser check, because the usage limit was reached.

### 2026-12-10 · MILESTONE · Ticket 43 done: the sample notes name seeded Contacts
**By:** Claude · **Refs:** ticket 43, AS-4.1, FR-030

**Pairing:** a new test pairs each sample with a Customer: MN-1 with Gulf Pearl Foodstuff Trading, MN-2 with Desert Falcon Logistics, and MN-3 with the first catering Customer (Al Barsha Catering Services). It checks that the person each sample names is a seeded Contact of that Customer, with the same role.

**What was wrong:** all three samples failed the test.

**Fix:** the notes and scripted Drafts were changed to match the seed, rather than the seed to match the notes.
- MN-1: Rania becomes Saeed, the finance manager.
- MN-2: Khalid is the finance manager, not the owner.
- MN-3: Fatima, the authorised signatory, becomes Rohan, the owner.

**Also updated:** the samples' `notes_sha256` were recomputed, and the frontend fixtures that quote them were updated. 66 backend and 12 frontend Follow-up tests pass. The VTT tests still use "Rania" as made-up transcript text, unrelated to MN-1.

### 2026-12-10 · MILESTONE · Ticket 44 done: email domains keep the whole trade name
**By:** Claude · **Refs:** ticket 44, FR-100

**Fix:** `_slug` in `seed/generators.py` no longer cuts at 24 characters, so Gulf Pearl's Contacts are `…@gulfpearlfoodstufftrading.example`. A unit test checks that every domain ends with the trade name's last word. One frontend fixture email was updated.

### 2026-12-10 · PROBLEM · Bumping the data set version renames every Contact
**By:** Claude · **Refs:** ticket 44, ticket 43, FR-100

**What happened:** ticket 44 suggested bumping `DATASET_VERSION` so that `up` would re-seed. But `_rng` seeds its random draws with that version, so the bump renamed every Contact. Ticket 43's new test caught it at once, because the samples' people were no longer Contacts.

**Decision:** the version stays at `2026.12-1`. Existing databases get the full email domains with `make refresh`, which re-seeds the business data and keeps the history.

### 2026-12-10 · MILESTONE · Ticket 45 done: "Not found in CBD policy" is said once
**By:** Claude · **Refs:** ticket 45, AS-3.4, FR-024

**Choice:** the chat keeps its translated title, and `AnswerStream` drops the same phrase from the start of the generated text, capitalising what follows. The title was kept because the Arabic view needs it, and the backend text was kept because the eval, the trace and FR-024's tests match it.

**Test:** the AS-3.4 frontend test now checks that the phrase appears exactly once, and 18 Q&A, Arabic and widget tests pass.

### 2026-12-10 · MILESTONE · Ticket 46 done: document types are translated
**By:** Claude · **Refs:** ticket 46, FR-110, AS-6.1

**Fix:** the Knowledge Base shows each document type through `kb.types.*`: Policy, Procedure, Product Sheet, Pricing, Standard and FAQ, keyed as `product_sheet` and so on. An unknown type falls back to its raw value. Titles stay English, left to right (FR-111).

**Open:** the six Arabic strings join the native-speaker review. 13 Arabic and Knowledge Base tests pass.

### 2026-12-10 · MILESTONE · Run 7 (tickets 42 to 47) done and reviewed
**By:** Claude · **Refs:** tickets 42 to 47, review of `a7bdcef..df4112e`

**Browser checks**, in Chrome on the user's stack after a rebuild and `make refresh`:
- **42:** the Digest is dated 10 December at 02:55 Dubai time, the seed day is 2026-12-10, and the meeting date defaults to the same day.
- **43:** MN-1 names Saeed, the finance manager, who can be ticked, and the Draft summary names him.
- **44:** the email goes to `saeed.alsuwaidi@gulfpearlfoodstufftrading.example`. These test Drafts were rejected, so nothing reached the Outbox.
- **45:** the cryptocurrency answer says "Not found in CBD policy" once.
- **46:** in Arabic, the Knowledge Base shows the document types translated.
- **47:** the widget button sits bottom-left in Arabic.

**Spec:** every acceptance criterion of tickets 42 to 47 is met and tested. The one deviation, not bumping the data set version in ticket 44, is logged as a PROBLEM above.

**Standards:**
- **Documentation:** plan §9.3 didn't list the new `BUSINESS_TIMEZONE` setting. Fixed in `a3bfc42`.
- **Duplicated Code:** the Q&A page and the widget each loaded the catalogue and held a trace drawer. They now share `QaChatPanel` (`df4112e`).
- **Judgement call, kept:** `AnswerStream` matches the backend's English not-found phrase. The frontend test pins it, and the backend text is fixed by FR-024's tests.

**Tests:** `make test` passed with 311 backend and 68 frontend tests, coverage 135 covered, 3 manual and 0 missing. The refactor was then checked with 25 Q&A, widget, Arabic and accessibility tests, and CI runs the full suite on the push.

### 2026-12-10 · DECISION · Skip the native-speaker review of the Arabic
**By:** user · **Refs:** US-7, FR-111, OPEN "The Arabic question labels need a native speaker's review"

The user chose not to have a native speaker review the Arabic. The Arabic strings stay as Claude wrote them: the question and topic labels, the interface, the chat and widget text, and the document types. This closes that OPEN entry.

### 2026-12-10 · MILESTONE · T-066 manual verification done, ticket 38 closed
**By:** user and Claude · **Refs:** T-066, AS-4.1c, SC-001 to SC-007, OPEN "Dictation needs checking by hand in Chrome"

- **The user** reported the last two checks passed: the demo script with the network disconnected (SC-007, AS-8.5), and dictation in Chrome (AS-4.1c). This closes the dictation OPEN entry.
- **Claude** had already checked the fresh clone, the online demo script and both languages in Chrome (entry above).
- **Every success criterion passes**, except the two missed timing targets, which stay as PROBLEMs the user has seen.
- **The UTC business date and the four small content issues** found in the checks were fixed in tickets 42 to 46.

The only OPEN entry left is the API-types question from run 5.


### 2026-12-10 · DECISION · P-09 becomes a final browser check, then a presentation update
**By:** user · **Refs:** P-09, tickets [39](../.scratch/sme-rm-assistant/issues/39-p-09-final-browser-check-and-screenshots.md) and [52](../.scratch/sme-rm-assistant/issues/52-p-09-presentation-screenshots.md)

P-09 is split in two. Ticket 39 is now the final browser check on the finished build. It runs after change tickets 48 to 51, writes the manual test cases and their results to `docs/testing/manual-test-cases.md`, and captures the screenshots into `presentation/assets/`. The new ticket 52 adds the screenshots to the "Prototype & Spec" tab and brings the stale phase table in "How it was built" up to date. `specs/tasks.md` stays as approved.

### 2026-12-10 · CHOICE · Response models describe what each route already sends
**By:** Claude · **Refs:** ticket 48, plan §7

- **Models:** the 13 routes that returned plain dicts now declare response models, in `app/schemas/api.py`. Each route still builds its dict, and FastAPI validates it against the model on the way out.
- **Draft payloads** reuse the stored payload models from `app/schemas/followup.py`, so a Draft is a union discriminated by `kind`.
- **Before and after:** I recorded all 34 responses from the old build and the new one (Digest, Q&A, Follow-up, Drafts, Outbox and Knowledge Base, as an RM and as the Team Lead). No field was dropped or added.
- **One change in spelling:** UTC timestamps are now written `…Z` instead of `…+00:00`, which is the same instant. The frontend parses every timestamp with `Date`, so nothing changes on screen.

### 2026-12-10 · CHOICE · The Q&A stream's events are named schemas in the OpenAPI document
**By:** Claude · **Refs:** ticket 48, plan §7, US-3

OpenAPI can't describe a server-sent event stream.
- **Models:** each event payload now has a model: `TokenEvent`, `CitationsEvent`, `FollowupsEvent`, `ErrorEvent` and `TraceEvent`.
- **In the schema:** `docs.install_openapi` adds them as components, with `QaEvent` as one of them. `POST /qa/ask` documents `text/event-stream` as `QaEvent`.
- **In the route:** the stream builds every event from these models, so the published schema is what is actually sent.

### 2026-12-10 · PROBLEM · openapi-typescript can't run on the frontend's TypeScript 7
**By:** Claude · **Refs:** ticket 48

- **What went wrong:** `openapi-typescript` 7.13 builds its output with the TypeScript 5 compiler API (`ts.factory`), which TypeScript 7 no longer has. As a dev dependency it picked up the project's TypeScript 7 as its peer and crashed.
- **First fix tried:** a pnpm `packageExtensions` entry, so the generator would get TypeScript 5 as its own dependency. pnpm still resolved the peer to TypeScript 7.
- **Second fix tried:** a pnpm `overrides` entry. Same result.
- **Where it ended up:** the generator runs through `pnpm dlx openapi-typescript@7.13.0`, which installs it with its own TypeScript 5 in a throwaway environment. The frontend's dependencies are unchanged.
- **Where it runs:** a new `api-types` Compose service on the frontend image's `deps` stage.

### 2026-12-10 · PROBLEM · Two faults in the first `api-types` command
**By:** Claude · **Refs:** ticket 48

- **Build output in the schema:** `compose run --build` printed BuildKit's progress to stdout, into the dumped schema. The command now builds first, as a separate step.
- **It couldn't repair itself:** the generator first ran in the frontend's test image. Building that image type-checks `src/`, which fails exactly when the generated types are out of date. It now runs in the `deps` stage, which doesn't compile `src/`.

### 2026-12-10 · CHOICE · The frontend's fixtures are checked against the backend's models, in the backend tests
**By:** Claude · **Refs:** ticket 48

- **Why not the typecheck:** the ticket asked for the fixtures to be typed against the generated types, so the typecheck would catch a mismatch. That doesn't work, because TypeScript widens string literals in imported JSON (`"High"` becomes `string`), so a fixture can never satisfy an enum field.
- **What I did instead:** a backend test validates every fixture in `src/test/fixtures/` against the response models and the Q&A event models.
- **It found two drifts right away:** a run ID `r-fail` and a user ID `u-1` that aren't UUIDs. Both fixtures are fixed. The test catches the same drift as a typecheck would, at `make test`.

### 2026-12-10 · MILESTONE · Ticket 48 done: the frontend's API types are generated from the backend's schema
**By:** Claude · **Refs:** ticket 48, plan §7, §9.1, §9.2, OPEN "The frontend's API types are written by hand, not generated as plan §7 says"

**What's in place:**
- **Command:** `make api-types` dumps the schema into `prototype/frontend/src/lib/openapi.json` and generates `src/lib/api-types.ts` from it. Both files are committed and marked as generated in `.gitattributes`.
- **Frontend:** the response types in `src/lib/*.ts` now come from `src/lib/schemas.ts`. Trace steps stay typed by hand, because the API types them only as objects.
- **`make test` fails when:**
  - the snapshot differs from the backend's current schema;
  - `api-types.ts` doesn't carry the hash of `openapi.json`;
  - a fixture no longer validates.

**Shown once by hand:**
1. I renamed `DigestEntry.exposure_aed` to `exposure`. The contract tests failed.
2. I regenerated. `tsc` failed in `DigestEntryCard.tsx` and `components.test.tsx`.
3. I reverted and regenerated. The typecheck was clean again.

**Checks:**
- 68 frontend tests and the contract tests pass, and the typecheck is clean.
- In Chrome, every page loads with no error: the Digest, a Q&A answer with its citations and follow-ups, Follow-up, the Drafts list and a Draft review, the Outbox and the Knowledge Base.

This closes the OPEN entry on hand-written API types.

### 2026-12-10 · CHOICE · The presentation container mounts the repo's files; it doesn't copy them into an image
**By:** Claude · **Refs:** ticket 49, plan §9.1

- **What:** the `presentation` service is plain `nginx:1.30.8-alpine`, the frontend's base image, with no build. It mounts `presentation/`, `specs/`, `docs/`, `logs/` and `GLOSSARY.md` read-only at the same relative layout, so every `../` link in the slides works.
- **Why mount:** an edit to the slides or a spec shows on reload, with no image to rebuild.
- **What's refused:** only those paths are mounted, so `/prototype/`, `/.env`, `/.git/` and `/README.md` return 404. So do dotfiles and the config file itself.
- **Config:** Markdown is served as `text/plain; charset=utf-8`, and folders get a listing.
- **Port:** 8090, set by `PRESENTATION_HOST_PORT`. The wrapper reads it from the environment or `.env` to print the link.

### 2026-12-10 · PROBLEM · The presentation's redirects dropped the host port
**By:** Claude · **Refs:** ticket 49

- **What went wrong:** in Chrome, http://localhost:8090 redirected to `http://localhost/presentation/`, without the port. nginx writes absolute redirects with its own port, 80, and the same happened to folder links without a trailing slash.
- **Fix:** `absolute_redirect off`, so the `Location` headers are relative.

### 2026-12-10 · MILESTONE · Ticket 49 done: the presentation has its own container
**By:** Claude · **Refs:** ticket 49, plan §4, §9.1 to §9.3, README "See the presentation"

- **`make up`:** starts the presentation with the app and prints `Presentation  http://localhost:8090` with the other URLs.
- **`make presentation`:** starts it alone, with `--wait` for its health check, and prints its link. `down` stops it.
- **Every wrapper is in step:** a new test checks that every `dev.py` command exists in `make` and `pnpm` too. Two more tests pin the service (image, profiles, read-only mounts) and the command.
- **README:** gives both ways to see the presentation, from the container or from disk, and says both need the internet for the CDN scripts. Plan §4 and §9 and `.env.example` match.
- **Checked in Chrome:** the slides load from the container, and all 16 of their links to repository files open, as text or a folder listing.

### 2026-12-10 · MILESTONE · Ticket 50 done: compact Digest cards in two columns
**By:** Claude · **Refs:** ticket 50, AS-2.1, AS-2.2, AS-2.5, AS-2.6, FR-016, plan §8

**What changed:** the look only. The data, the ranking and the trace button are unchanged.
- **Layout:** the ranked `<ol>` is a grid, two columns from `lg` and one below that. It fills row by row and keeps rank order for the keyboard and screen readers, and cards keep their own height (`items-start`).
- **The card:** less padding, a round rank badge, and the name with the code and Exposure on a quiet line below. Alert chips and figures are tighter, the reason and talking points sit under a thin rule, and there's a small trace link.
- **Colour:** the card's start edge (`border-s-4`) takes the colour of its highest Alert severity, using the chips' red, amber and slate.
- **Summary line:** the "no action" line gets a check icon and a light border.

**Tests:** three new tests cover the grid and rank order, the rank badge and the severity accent (High and Medium). 37 Digest, component, Arabic, accessibility and trace tests pass, and the typecheck is clean.

**Checked in Chrome:**
- **As Aisha:** two columns, with four Customers fully visible in a 695 px-high view, and no card overflows.
- **As the Team Lead:** the same layout, with the RM picker at the end of the header row.
- **In Arabic:** the grid and the accent edge mirror (card 1 on the right, accent on its right edge), and the reasons stay English, left to right.

### 2026-12-10 · OPEN · The user to look at the new Digest
**By:** Claude · **Refs:** ticket 50

A check for the user that doesn't block anything: whether the compact two-column Digest looks right. It's on http://localhost:8080/digest.


### 2026-12-10 · DECISION · Clean up unused development files last, and keep the AI logs
**By:** user · **Refs:** ticket [53](../.scratch/sme-rm-assistant/issues/53-change-repository-cleanup.md)

After the last ticket run, ticket 53 removes `.scratch/initial-history/` and the two skills that were never run (`retro`, `to-spec`, to be confirmed by the ticket), and tidies `skills-lock.json`. Kept: every file in `logs/` (existing entries unedited), the tickets and `runs.md`, the skills that built the project, `AGENTS.md`, `docs/agents/`, `ASSIGNMENT.md` and the MAF spike script. No dead-code scan.

### 2026-12-10 · CHOICE · Mobile breakpoints: md for the navigation and tap targets, sm for the tightest parts, lg for the long header labels
**By:** Claude · **Refs:** ticket 51, NFR-008, plan §8

- **Below `md` (768 px):**
  - the tabs collapse into the page menu;
  - buttons, inputs and selects reach 40 px, as minimum sizes in the UI kit's variants, so wrapping buttons still grow;
  - `text-xs` becomes 14 px, through one unlayered rule in `index.css`, not per component;
  - the Knowledge Base tables become cards.
- **Below `sm` (640 px):**
  - the app name and the language icon go;
  - the Q&A widget becomes a full-screen sheet;
  - each Digest Alert's figures move under its chip.
- **Below `lg` (1024 px):** the header keeps its long labels hidden (the full badge, the user's name and the telemetry text). At 768 px they overflowed the tablet header by 52 px.

### 2026-12-10 · CHOICE · The phone navigation is a Radix dropdown menu that names the current page
**By:** Claude · **Refs:** ticket 51, NFR-009

- **What:** below `md`, one full-width button says which page you're on ("Pages, current page: Outbox" to a screen reader). It opens the six pages, with the current one marked `aria-current="page"` and a check, plus the telemetry link.
- **Why Radix:** its dropdown menu, which the user menu already uses, gives arrow keys, Enter, Escape and focus return. A sheet with its own focus handling would have added code for the same result.
- **Tests:** three tests cover marking the current page, keyboard use, and Escape returning focus.

### 2026-12-10 · CHOICE · The Knowledge Base tables become cards through CSS, not a second set of markup
**By:** Claude · **Refs:** ticket 51

- **How:** below `md`, the table, its body and its rows display as blocks, the header row is visually hidden, and each cell shows its column name from `data-label` as a "label: value" line.
- **Accessibility:** explicit `role="table"`, `row`, `cell` and `columnheader` keep the table semantics that `display: block` drops in Chrome.
- **Why not separate card markup:** one DOM means the page's tests didn't change. Separate markup would have doubled every document title on the page.

### 2026-12-10 · PROBLEM · Measuring phone widths in a desktop Chrome window
**By:** Claude · **Refs:** ticket 51

- **The limit:** a desktop Chrome window can't be narrowed to 360 px, and the browser tools can't switch on the device view.
- **What I did instead:** each page was loaded in a same-origin iframe 360, 390 or 768 px wide, where media queries follow the iframe's width. A script then measured:
  - the horizontal scroll;
  - every element past the right edge;
  - every control under 40 px tall;
  - the smallest text size.
- **What it found and I fixed:**
  - the Follow-up sample buttons, which didn't wrap because of `shrink-0`;
  - two long email addresses (Draft review, Outbox), which now break anywhere;
  - the tablet header;
  - 12 px text.
- **False alarms:** in Arabic the check flagged full-width containers, because the iframe's scrollbar sits on the left in right-to-left mode. The horizontal scroll was 0 on every page.

### 2026-12-10 · MILESTONE · Ticket 51 done: every page works on a phone and a tablet
**By:** Claude · **Refs:** ticket 51, NFR-008 (amended), NFR-009, FR-110, plan §8

**Measured:** 7 pages (Digest, Q&A, Follow-up, Drafts, Draft review, Outbox, Knowledge Base) × 360, 390 and 768 px × English and Arabic, 42 combinations.
- No page scrolls sideways.
- At 360 and 390 px no control is under 40 px tall and no text is under 14 px. The Drafts row links are covered by their whole row.

**Walked through at 390 px in Chrome:**
1. Sign-in page: the form and the "Demo only" panel stack, and quick sign-in works.
2. Digest, and the page menu.
3. A Q&A answer, with its citation popover inside the screen.
4. The widget on the Outbox page, as a full-screen sheet that carries the conversation on.
5. A Follow-up for Gulf Pearl with MN-1: the Draft review fits, and Approve and Reject sit at the bottom at 40 px. I approved this test batch, so one email is now in Aisha's Outbox.
6. The Outbox, the Knowledge Base cards, and the trace drawer at full width.
7. The Digest in Arabic, mirrored.

**Tests:** 74 frontend tests pass, 3 of them new for the page menu, and the typecheck is clean. NFR-008 is amended in the spec.

### 2026-12-10 · OPEN · The user to try the app on a phone
**By:** Claude · **Refs:** ticket 51

A check for the user that doesn't block anything: try the app on a real phone, or in Chrome's device view (F12, then the device toolbar), and report anything that looks wrong. Claude's checks used iframes of phone width in desktop Chrome.

### 2026-12-10 · MILESTONE · Run 48–51 reviewed: one Standards fix, two criteria ticked too early
**By:** Claude · **Refs:** tickets 48–51

I reviewed `bdcf534..77e6431` on the two axes.

## Standards
- **The page menu (ticket 51):** with no matching page, its screen-reader name would have read "Pages, current page: " with nothing after it. It now falls back to the visible "Pages" label. Fixed.
- **Smells checked:** nothing else. The two `break-all` email addresses repeat one class name, not logic, so I left them.

## Spec
- **Ticket 51, criterion 2:** I had ticked it before seeing sign-in, the widget and the trace drawer at every width and in both languages. Measured since: all 18 pass, with no sideways scrolling. The widget at 360 px in Arabic sat 15 px in from the left, but that was the iframe's scrollbar, which right-to-left puts on the left.
- **Ticket 51, criterion 4:** I had ticked it before `make test` and CI ran. Since then `make test` has passed: 320 backend and 74 frontend tests; 135 spec IDs covered, 3 manual, 0 missing. CI runs on the push of this fix.
- **Tickets 48–50:** every criterion was already seen to pass.
