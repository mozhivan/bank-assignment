# Commit plan and history

Status: updated 2026-12-09. 19 commits on `main`, all pushed to the private GitHub repository `mozhivan/bank-assignment` (`origin`).

Format: [`docs/agents/commits.md`](../../docs/agents/commits.md). One line, `<type>(<scope>): <description>`, with a task ID as the scope where there is one. Each commit also carries the Claude co-author trailer.

## 1. Initial history (planned and made together)

The files already existed in their final state when the repository was created, so each file went into exactly one commit. The order follows the order the work was done, so the history reads like the project's life cycle.

| # | Hash | Commit message | Files |
|---|---|---|---|
| 1 | `58b6500` | `chore: add gitignore and LF line-ending rules` | `.gitignore`, `.gitattributes` |
| 2 | `c18b1d2` | `docs: add assignment brief` | `ASSIGNMENT.md` |
| 3 | `5f4ba33` | `chore: add engineering agent skills` | `.claude/skills/**`, `skills-lock.json` |
| 4 | `69238ec` | `docs: add agent conventions for issues, domain docs and commits` | `AGENTS.md`, `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, `docs/agents/commits.md` |
| 5 | `12af5ad` | `docs(research): add UAE banking, regulation and cloud research` | `docs/research/uae-context.md` |
| 6 | `78a248b` | `docs: add domain glossary and ADRs 0001-0004` | `GLOSSARY.md`, `docs/adr/0001-*.md` to `docs/adr/0004-*.md` |
| 7 | `6d4e026` | `docs(spec): add prototype specification` | `specs/spec.md` |
| 8 | `264672c` | `docs(plan): add implementation plan` | `specs/plan.md` |
| 9 | `d69c58f` | `docs(tasks): add implementation task breakdown` | `specs/tasks.md` |
| 10 | `740db97` | `docs(logs): add implementation logs for phases 00-03` | `logs/README.md`, `logs/00-*.md` to `logs/03-*.md` |
| 11 | `93cbcfa` | `chore: add initial commit plan` | `.scratch/initial-history/commit-plan.md` |

## 2. Commits since then (one per piece of work)

| # | Hash | Commit message | Files | Phase |
|---|---|---|---|---|
| 12 | `04cab14` | `docs(logs): record initial history and github remote` | `logs/03-planning.md`, this file | 03 |
| 13 | `519469b` | `docs(tasks): mark task breakdown approved and close phase 03` | `specs/tasks.md`, `logs/03-planning.md` | 03 |
| 14 | `8606873` | `feat(P-01): add presentation with overview and sections 1-4` | `presentation/index.html`, `logs/04-presentation.md`, `logs/README.md` | 04 |
| 15 | `2555f21` | `build(T-001): add command runner with make and pnpm wrappers` | `scripts/dev.py`, `scripts/dev.mjs`, `Makefile`, `package.json`, `pnpm-lock.yaml`, `.editorconfig`, `.env.example`, `.gitattributes`, `README.md`, `logs/05-prototype-build.md`, `logs/README.md` | 05 |
| 16 | `e136d9e` | `chore: update commit plan with history since initial commits` | this file | 05 |
| 17 | `92dbd6f` | `chore: add implement-spec, implement, tdd and to-tickets skills` | `.claude/skills/{implement,implement-spec,tdd,to-tickets}/**` as installed, `skills-lock.json`, `logs/05-prototype-build.md` | 05 |
| 18 | `22e7f8e` | `chore: adapt implementation skills to this repo's tickets and commits` | the four `SKILL.md` files, `docs/agents/issue-tracker.md`, `docs/agents/commits.md`, `logs/05-prototype-build.md` | 05 |
| 19 | `fd31f4d` | `docs(tasks): split task breakdown into ticket files and a runs plan` | `.scratch/sme-rm-assistant/issues/*.md` (39), `.scratch/sme-rm-assistant/runs.md`, `logs/05-prototype-build.md` | 05 |

## 3. Planned next (ticket runs)

The remaining tasks are built by `/implement-spec`, one run per track, as listed in [`.scratch/sme-rm-assistant/runs.md`](../sme-rm-assistant/runs.md). Each run:

- commits straight to `main`, one commit per ticket, `<type>(<task ID>): <description>`, with the ticket file and its `logs/` entries in the same commit, plus `fix(...)` commits from the end-of-run review;
- pushes `main` after every ticket.

Feature requests and bug fixes after that are tickets from 40 on. They run with `--branch fix/<slug>` or `--branch feat/<slug>`, get a PR, and the user merges it with **Rebase and merge**, so `main` still has one commit per ticket.

**Changed on 2026-12-09:** the user chose to have change requests committed straight to `main` as well. Tickets 40 (Restricted Documents hidden from the Knowledge Base page) and 41 (chat-style Q&A) went in as `876ea81` (the spec amendment), `652c57c` and `cc75d09`, without a branch or PR. The branch-and-PR route stays available for changes the user wants to review first.

The planned messages for Track A (T-002 to T-007) from the previous version of this file still apply as a guide. Messages may be adjusted to what each ticket actually delivers.

## Notes

- **Line endings.** `.gitattributes` stores every text file with LF, so commit 1 had to go first. "CRLF will be replaced by LF" warnings on Windows are expected.
- **Not committed.** `.claude/settings.local.json`, `.env` and anything else matched by `.gitignore`.
- **Logs travel with the work.** Since commit 12, a log entry goes in the same commit as the work it describes.
- **The ticket loop** commits without asking each time, because starting `/implement-spec` counts as the request (`docs/agents/commits.md`).
- **This file** is updated when the history changes direction, not after every commit; `git log --oneline` is the source of truth.
