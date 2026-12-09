# Phase 03: Planning

**Goal:** turn the approved spec into a technical plan (`plan.md`), then into ordered tasks linked to requirement IDs (`tasks.md`).
**Outputs:** [`specs/plan.md`](../specs/plan.md), [`specs/tasks.md`](../specs/tasks.md)
**Status:** Done 2026-12-09. `plan.md` and `tasks.md` are approved.

**Summary:** The plan covers the architecture, repository layout, backend modules, data model for four databases, API, frontend, Compose services, commands, testing and CI, plus risks and spikes.

---

### 2026-12-09 · RESEARCH · The development machine has no `make`
**By:** Claude

The Windows 11 machine has Docker 29.9, Compose 5.6, Python 3.13 and Node 24, but no `make` and no `uv`. The wrapper commands from FR-141 therefore can't rely on `make`.

### 2026-12-09 · CHOICE · `dev.py` as the task runner
**By:** Claude · **Refs:** plan §9.2

One script using only the Python standard library gives the same commands on Windows, macOS, Linux and CI (`python dev.py up`, `refresh`, `reset`, `test`, `eval`, `timings`). A thin `Makefile` mirrors it. Alternatives considered: separate PowerShell and Bash scripts, which would drift apart, or `just`, which needs installing.

### 2026-12-09 · CHOICE · The outbox lives in the CRM database
**By:** Claude · **Refs:** plan §5.7, spec FR-042

The approved Call Report, Tasks and email must be saved together, all or nothing. Putting the outbox in `crm` makes that one local transaction. Marking the Drafts approved in `assistant` comes second and can be retried safely, because the CRM write can't happen twice for the same batch. This avoids a transaction spanning two databases.

### 2026-12-09 · CHOICE · The Q&A refusal threshold uses cosine similarity, not the fused score
**By:** Claude · **Refs:** plan §5.4, spec FR-024

Scores from reciprocal rank fusion can't be compared from one query to the next, so they can't support a fixed threshold. The "not found" decision uses the best cosine similarity among the top 5 passages instead, calibrated with the eval set.

### 2026-12-09 · CHOICE · The audit log is protected by the database, not just the code
**By:** Claude · **Refs:** plan §5.9, spec FR-061

The runtime database role has no `UPDATE` or `DELETE` on `audit_events`, and a trigger rejects updates. This is a stronger governance story for the tech manager than a promise in the code.

### 2026-12-09 · CHOICE · Fixed IDs derived from business keys
**By:** Claude · **Refs:** plan §5.12, spec FR-105

Every seeded record gets an ID derived from a stable key (UUIDv5), so refresh recreates records with the same IDs, and Drafts, traces and audit events still point at the right Customers.

### 2026-12-09 · CHOICE · Spike the Microsoft Agent Framework API before building
**By:** Claude · **Refs:** plan §15 R-1

MAF is new, and its Python API has been changing. The plan names concepts (custom chat client, human-in-the-loop pause, saved state) and leaves exact class names to a spike, T-003, which runs first. Fallback if saving workflow state isn't workable: keep the pending decision in the Drafts table and start a new run on approval, which still meets FR-036.

### 2026-12-09 · OPEN · `plan.md` waiting for the user's review
**By:** Claude · **Refs:** plan §16

Nine choices are listed in §16 for the user to review. The plan refers to tasks T-003, T-020 and T-061, which `tasks.md` must keep those numbers for.

### 2026-12-09 · DECISION · `make` from WSL, plus `npm` script wrappers
**By:** User · **Refs:** plan §9.2

`dev.py` stays as the task runner. The user will run `make` from WSL, and every command is also available as an `npm run` script through a Node wrapper. The runner scripts live in `scripts/`.

### 2026-12-09 · CHOICE · One logic layer, two thin wrappers
**By:** Claude · **Refs:** plan §4, §9.2, R-5, R-7

All logic stays in `scripts/dev.py`. The `Makefile` and `scripts/dev.mjs` (behind `package.json`) only pass the command and its arguments through, so the three entry points can't behave differently. `dev.mjs` uses only Node built-ins and finds Python as `python3`, then `python`, then `py -3`. The `Makefile` needs LF line endings to work in WSL, so this is enforced through `.gitattributes` and `.editorconfig`.

### 2026-12-09 · DECISION · pnpm instead of npm
**By:** User · **Refs:** plan §2, §9.2

The Node wrapper scripts run through pnpm (`pnpm run <script>`).

### 2026-12-09 · CHOICE · pnpm for the frontend too, through Corepack, always with `pnpm run`
**By:** Claude · **Refs:** plan §2, R-8

Claude applied pnpm to the frontend as well, so the project uses one package manager. pnpm isn't installed on the machine, but Corepack (bundled with Node 24) provides it from the `packageManager` field after `corepack enable pnpm`. Docs always say `pnpm run <script>`, because pnpm's own commands win over scripts with the same name (`pnpm up` means `pnpm update`, not our `up` script).

### 2026-12-09 · MILESTONE · `plan.md` approved
**By:** User · **Refs:** [`specs/plan.md`](../specs/plan.md)

The plan is approved with two review changes: `make` from WSL, with pnpm-run Node wrappers. The other eight choices in §16 were accepted as drafted.

### 2026-12-09 · CHOICE · `tasks.md` covers the presentation too
**By:** Claude · **Refs:** [`specs/tasks.md`](../specs/tasks.md) Track P

The agreed order of work is presentation first, then the prototype, then screenshots. `tasks.md` therefore has a presentation track (P-01 to P-06, plus P-09) alongside the prototype tracks A–F (T-001 to T-066), so one file drives the whole build. P-04 adds a "How it was built" tab drawn from `logs/`, which was the user's reason for keeping logs.

### 2026-12-09 · CHOICE · Task order puts the risky parts first
**By:** Claude · **Refs:** tasks T-003, T-020

The Microsoft Agent Framework spike (T-003) runs before the backend skeleton, so an API surprise is found before any code depends on it. The Reference Document content (T-020) has no dependencies and can start straight away, because the scripted Q&A quotes depend on it.

### 2026-12-09 · RESEARCH · Every spec requirement is delivered by a task
**By:** Claude · **Refs:** tasks.md "Coverage check"

A script compared the 90 FR, NFR and SC IDs in `spec.md` with the IDs on the tasks' "Delivers" lines. None was missing.

### 2026-12-09 · OPEN · `tasks.md` waiting for the user's review
**By:** Claude

### 2026-12-09 · DECISION · Git repository and commit format
**By:** User · **Refs:** [`docs/agents/commits.md`](../docs/agents/commits.md), [`.scratch/initial-history/commit-plan.md`](../.scratch/initial-history/commit-plan.md)

The user asked for a Git repository named `bank-assignment` and a commit format: one line, a short description of what was done, a standard prefix, and an optional ticket number. The repository is initialised locally on `main`. The existing files are split into 11 commits that follow the order the work was done.

### 2026-12-09 · CHOICE · Ticket IDs as the commit scope, LF line endings
**By:** Claude

The scope in `type(scope): description` is a task ID from `tasks.md` when there is one (`feat(T-021): ...`), otherwise a short area name. No commit body: explanations go in `logs/` or an ADR. `.gitattributes` stores all text files with LF, because some files on disk have CRLF endings and plan risk R-5 needs LF for the `Makefile` in WSL.

### 2026-12-09 · BLOCKER · No GitHub remote yet *(resolved, see below)*
**By:** Claude

The GitHub CLI (`gh`) is not installed, so the `bank-assignment` repository exists only locally. A remote needs either `gh` or a repository the user creates on github.com.

### 2026-12-09 · MILESTONE · Initial history committed
**By:** Claude · **Refs:** `git log` (58b6500 to 93cbcfa)

The 11 planned commits are on `main`, and the working tree was clean afterwards. This entry and the plan's status line go in the next commit.

### 2026-12-09 · DECISION · Private GitHub repository created
**By:** User · **Refs:** `origin` = github.com/mozhivan/bank-assignment

The user asked for the repository on GitHub. The GitHub CLI turned out to be installed but missing from the shell's PATH (`C:\Program Files\GitHub CLI\gh.exe`), and was already signed in. The repository was created as **private**, because it carries CBD branding and should not be public without the user deciding so. `main` is pushed and tracks `origin/main`.

### 2026-12-09 · MILESTONE · `tasks.md` approved, Phase 03 closed
**By:** User · **Refs:** [`specs/tasks.md`](../specs/tasks.md)

The user approved `tasks.md` without changes. Phase 04 (presentation) starts with P-01.
