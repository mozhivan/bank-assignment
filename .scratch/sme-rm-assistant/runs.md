# Runs plan: SME RM Assistant prototype

Status: planned 2026-12-09. Tickets: [`issues/`](./issues/) (39 open, split from [`specs/tasks.md`](../../specs/tasks.md); T-001 and P-01 to P-06 were already done).

Each run is one command in Claude Code. A run builds its tickets one at a time, commits each ticket, pushes the run's branch after every ticket, and ends with a `review-mp` review and a PR that's ready to review. How a run works: [`implement-spec`](../../.claude/skills/implement-spec/SKILL.md). Ticket statuses: [`docs/agents/issue-tracker.md`](../../docs/agents/issue-tracker.md).

## Before each run

1. The previous run's PR is merged into `main` with **Rebase and merge**, and parked tickets are answered. Each run branches from `main`, so it needs the previous run's work there.
2. `git checkout main && git pull`, and the working tree is clean.
3. Docker Desktop is running, and `.env` exists (copied from `.env.example`).
4. Start a fresh Claude Code session, so the run starts with an empty context.

## Runs

| # | Command | Tickets | Branch | What you can check at the end | Human checkpoints |
|---|---|---|---|---|---|
| 1 | `/implement-spec specs/spec.md 01-06` | 01–06: T-002 to T-007 (Track A, foundations) | `impl/01-06` | `make up` starts Postgres, the Aspire Dashboard, the backend and the frontend shell; `make test` prints the coverage matrix | **02 (T-003)** parks if the MAF spike fails; the plan R-1 fallback is your decision |
| 2 | `/implement-spec specs/spec.md 07-12` | 07–12: T-010, T-011, T-020 to T-023 (Track B, data and knowledge) | `impl/07-12` | `make up` seeds and ingests; `make refresh` and `make reset` work; 12 Reference Documents generated | **09 (T-020)**: look through a sample of the document content (logged as OPEN, doesn't block) |
| 3 | `/implement-spec specs/spec.md 13-17` | 13–17: T-030 to T-034 (Track C, shared platform) | `impl/13-17` | Sign-in, Portfolio access checks, traces in the dashboard, guardrails, the mock chat client | none expected |
| 4 | `/implement-spec specs/spec.md 18-23` | 18–23: T-040 to T-045 (Track D, use cases) | `impl/18-23` | Daily Digest, Q&A, Follow-up with approval, and the Knowledge Base API all pass their acceptance tests | none expected |
| 5 | `/implement-spec specs/spec.md 24-31` | 24–31: T-050 to T-057 (Track E, frontend) | `impl/24-31` | Every page at `:8080`, in English and Arabic | **28 (T-054)**: dictation in Chrome (logged as OPEN, doesn't block) |
| 6 | `/implement-spec specs/spec.md 32-37` | 32–37: T-060 to T-065 (Track F, quality and handover) | `impl/32-37` | `make eval`, timings report, CI workflow, README and demo script | **36 (T-064)**: check the first CI run on GitHub |
| — | by hand | 38: T-066 final manual verification | — | Fresh clone, demo with and without network, dictation, both languages | **Whole ticket is yours.** Write the results under `## Comments` in ticket 38 and set `Status: done` |
| 7 | `/implement-spec specs/spec.md 39` | 39: P-09 prototype screenshots | `impl/39` | Screenshots in the presentation's "Prototype & Spec" tab | none expected |

## Variations

- **One ticket by hand:** `/implement 07` builds ticket 07 on the current branch, commits it and runs `review-mp`, without pushing.
- **Bigger runs:** `/implement-spec specs/spec.md 01-12` (or `all`) works too. Runs end at track boundaries so you review about 5 to 8 commits at a time.
- **Resuming:** if a run stops (three parked tickets, or the session ends), answer the parked tickets and re-run the same command. The run continues on its existing branch from the next open ticket.
- **By track:** `track-a` … `track-f` and `track-p` select the same tickets as the ranges above.
