# Runs plan: SME RM Assistant prototype

Status: planned 2026-12-09, updated the same day: runs now commit to `main`. Tickets: [`issues/`](./issues/) (39 open, split from [`specs/tasks.md`](../../specs/tasks.md); T-001 and P-01 to P-06 were already done).

Each run is one command in Claude Code. One agent, the session you start it in, gathers the context and builds the run's tickets itself, one at a time on `main`. It commits each ticket and pushes `main` after every ticket. It ends by reviewing the run's commits itself, on `review-mp`'s two axes (Standards and Spec), plus fix commits if the review finds real problems. Subagents are used only for small, quick lookups. How a run works: [`implement-spec`](../../.claude/skills/implement-spec/SKILL.md). Ticket statuses: [`docs/agents/issue-tracker.md`](../../docs/agents/issue-tracker.md).

## Before each run

1. You're on `main`, up to date with `origin/main` (`git pull`), and the working tree is clean.
2. The previous run's parked tickets (`Status: ready-for-human`) are answered, if the next run depends on them.
3. Docker Desktop is running, and `.env` exists (copied from `.env.example`).
4. Start a fresh Claude Code session, so the run starts with an empty context. One agent carries the whole run, so a clean start matters.

## Prototype runs (on `main`)

| # | Command | Tickets | What you can check at the end | Human checkpoints |
|---|---|---|---|---|
| 1 | `/implement-spec specs/spec.md 01-06` | 01–06: T-002 to T-007 (Track A, foundations) | `make up` starts Postgres, the Aspire Dashboard, the backend and the frontend shell; `make test` prints the coverage matrix | **02 (T-003)** parks if the MAF spike fails; the plan R-1 fallback is your decision |
| 2 | `/implement-spec specs/spec.md 07-12` | 07–12: T-010, T-011, T-020 to T-023 (Track B, data and knowledge) | `make up` seeds and ingests; `make refresh` and `make reset` work; 12 Reference Documents generated | **09 (T-020)**: look through a sample of the document content (logged as OPEN, doesn't block) |
| 3 | `/implement-spec specs/spec.md 13-17` | 13–17: T-030 to T-034 (Track C, shared platform) | Sign-in, Portfolio access checks, traces in the dashboard, guardrails, the mock chat client | none expected |
| 4 | `/implement-spec specs/spec.md 18-23` | 18–23: T-040 to T-045 (Track D, use cases) | Daily Digest, Q&A, Follow-up with approval, and the Knowledge Base API all pass their acceptance tests | none expected |
| 5 | `/implement-spec specs/spec.md 24-31` | 24–31: T-050 to T-057 (Track E, frontend) | Every page at `:8080`, in English and Arabic | **28 (T-054)**: dictation in Chrome (logged as OPEN, doesn't block) |
| 6 | `/implement-spec specs/spec.md 32-37` | 32–37: T-060 to T-065 (Track F, quality and handover) | `make eval`, timings report, CI workflow, README and demo script | **36 (T-064)**: check the first CI run on GitHub |
| — | by hand | 38: T-066 final manual verification | Fresh clone, demo with and without network, dictation, both languages | **Whole ticket is yours.** Write the results under `## Comments` in ticket 38 and set `Status: done` |
| 7 | `/implement-spec specs/spec.md 39,52` (after tickets 48 to 51) | 39: P-09 final browser check, manual test cases and screenshots; 52: P-09 screenshots in the presentation | `docs/testing/manual-test-cases.md` filled in, screenshots in `presentation/assets/` and in the "Prototype & Spec" tab | **39**: dictation, offline demo and real phone rows (logged as OPEN, don't block); **52**: your look at the gallery (OPEN, doesn't block) |
| 8 | `/implement-spec specs/spec.md 53` | 53: remove unused development files | `.scratch/initial-history/`, the unused `retro` and `to-spec` skills and stale `skills-lock.json` entries removed; logs kept; phase 06 closed | none expected |

## Feature requests and bug fixes (on their own branch)

Work you want to review before it reaches `main` goes on its own branch, with a PR you merge.

1. **Make the ticket(s).** Describe the request or bug, then run `/to-tickets` (normal mode, not split mode). New tickets continue the numbering from **40**, with `Track: change` and, where it applies, `Delivers:` naming the spec IDs they change. If the request changes the spec itself, update `specs/spec.md` first (an ADR too, if a decision changes).
2. **Run them on a branch:**

   | Kind | Example command |
   |---|---|
   | Bug fix | `/implement-spec specs/spec.md 40 --branch fix/digest-tie-break` |
   | Feature request | `/implement-spec specs/spec.md 41-43 --branch feat/csv-export` |

   The run creates the branch from `main` (or continues it if it exists), pushes after every ticket, opens a draft PR, reviews its own commits, and marks the PR ready.
3. **Merge the PR yourself.** **Rebase and merge** keeps one commit per ticket on `main`.

Branch names follow `fix/<slug>` and `feat/<slug>`. Leaving out `--branch` runs the tickets on whatever branch is checked out.

## Variations

- **One ticket by hand:** `/implement 07` builds ticket 07 on the current branch, commits it and reviews its own diff, without pushing.
- **Bigger runs:** `/implement-spec specs/spec.md 01-12` (or `all`) works too, but one agent carries the whole run, so its context fills up and gets compacted more often. Runs end at track boundaries, which keeps each run to 5 to 8 tickets and the end-of-run review small.
- **Resuming:** if a run stops (three parked tickets, or the session ends), answer the parked tickets and re-run the same command in a fresh session. Done tickets are skipped. A ticket left `in-progress` is picked up again, and uncommitted work on it is the only change the pre-flight allows.
- **By track:** `track-a` … `track-f` and `track-p` select the same tickets as the ranges above.
