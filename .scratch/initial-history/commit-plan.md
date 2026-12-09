# Commit plan and history

Status: updated 2026-12-09. 15 commits on `main`, all pushed to the private GitHub repository `mozhivan/bank-assignment` (`origin`).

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

## 3. Planned next (Track A, foundations)

One commit per task, each with its `logs/05-prototype-build.md` entries. Messages may be adjusted to what the task actually delivers.

| Task | Planned commit message |
|---|---|
| T-002 | `build(T-002): add compose base with postgres and aspire dashboard` |
| T-003 | `chore(T-003): add agent framework spike with mock client and checkpoints` |
| T-004 | `feat(T-004): add backend skeleton with config, health and telemetry` |
| T-005 | `feat(T-005): add migrations, roles and insert-only audit table` |
| T-006 | `feat(T-006): add frontend skeleton with routing and i18n` |
| T-007 | `test(T-007): add test harness and requirement coverage report` |

## Notes

- **Line endings.** `.gitattributes` stores every text file with LF, so commit 1 had to go first. "CRLF will be replaced by LF" warnings on Windows are expected.
- **Not committed.** `.claude/settings.local.json`, `.env` and anything else matched by `.gitignore`.
- **Logs travel with the work.** Since commit 12, a log entry goes in the same commit as the work it describes.
- **This file** is updated when the history changes direction, not after every commit; `git log --oneline` is the source of truth.
