# Commit plan: initial history

Status: proposed, waiting for the user's approval. Nothing is committed yet.

The repository is local (`git init -b main`). The planned GitHub name is **`bank-assignment`**; no remote is set up yet because the GitHub CLI (`gh`) is not installed.

All files already exist in their final state, so each file goes into exactly one commit. The commits follow the order the work was done, so the history reads like the project's life cycle. Format: [`docs/agents/commits.md`](../../docs/agents/commits.md).

| # | Commit message | Files |
|---|---|---|
| 1 | `chore: add gitignore and LF line-ending rules` | `.gitignore`, `.gitattributes` |
| 2 | `docs: add assignment brief` | `ASSIGNMENT.md` |
| 3 | `chore: add engineering agent skills` | `.claude/skills/**`, `skills-lock.json` |
| 4 | `docs: add agent conventions for issues, domain docs and commits` | `AGENTS.md`, `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, `docs/agents/commits.md` |
| 5 | `docs(research): add UAE banking, regulation and cloud research` | `docs/research/uae-context.md` |
| 6 | `docs: add domain glossary and ADRs 0001-0004` | `GLOSSARY.md`, `docs/adr/0001-*.md` to `docs/adr/0004-*.md` |
| 7 | `docs(spec): add prototype specification` | `specs/spec.md` |
| 8 | `docs(plan): add implementation plan` | `specs/plan.md` |
| 9 | `docs(tasks): add implementation task breakdown` | `specs/tasks.md` |
| 10 | `docs(logs): add implementation logs for phases 00-03` | `logs/README.md`, `logs/00-*.md` to `logs/03-*.md` |
| 11 | `chore: add initial commit plan` | `.scratch/initial-history/commit-plan.md` |

## Notes

- **Line endings.** Some files on disk have Windows (CRLF) line endings. `.gitattributes` makes Git store every text file with LF, so commit 1 must go first. Git may print "CRLF will be replaced by LF" warnings; they're expected.
- **Not committed.** `.claude/settings.local.json` (personal settings) and anything matched by `.gitignore`. None exists yet.
- **Why logs come last.** `AGENTS.md` and the logs describe all earlier steps, so the logs commit closes Phase 00–03. From now on, a log entry goes in the same commit as the work it describes.
- **Before running.** Check `git status` shows only the files listed above. Each commit is made with `git add <files>` and `git commit -m "<message>"`, plus the Claude co-author trailer.
