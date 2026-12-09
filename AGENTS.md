## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Implementation logs

Keep `logs/` up to date throughout the work: one file per phase, with short tagged entries (DECISION, CHOICE, RESEARCH, PROBLEM, BLOCKER, OPEN, MILESTONE). Add an entry whenever a decision is made, an engineering choice is taken without asking, something goes wrong, or a phase output is finished. Format and phase list: `logs/README.md`.

## Commits

One-line messages: `<type>(<scope>): <description>`, with a standard prefix and an optional ticket ID from `specs/tasks.md` as the scope. Commit only when the user asks. Format and examples: `docs/agents/commits.md`.
