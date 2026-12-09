# Commit format

Every commit message is **one line**: a prefix, then a short description of what was done.

```
<type>(<scope>): <description>
```

- **type** (required): one of the standard prefixes below.
- **scope** (optional): a ticket ID from `specs/tasks.md` (`T-021`, `P-03`) or a short area name (`spec`, `plan`, `logs`, `research`). If a commit delivers a task, use the task ID. List up to two IDs with a comma: `feat(T-040,T-041): ...`.
- **description** (required): imperative mood ("add", not "added" or "adds"), lower case, no full stop at the end, at most 72 characters for the whole line.

No body. If something needs explaining, it belongs in `logs/` or an ADR, not in the commit.

Commits written with Claude also carry a `Co-Authored-By:` trailer, separated from the line by a blank line. The trailer is metadata, not part of the message.

## Types

| Type | Use for |
|---|---|
| `feat` | New behaviour in the prototype or presentation |
| `fix` | A bug fix |
| `docs` | Specs, ADRs, glossary, research, logs, README |
| `test` | Tests or the eval harness only |
| `refactor` | A code change that changes no behaviour |
| `build` | Dockerfiles, Compose, dependencies, `Makefile`, `scripts/` |
| `ci` | `.github/workflows/` |
| `chore` | Repository housekeeping: ignore files, tooling config, skills |
| `style` | Formatting only |
| `perf` | Speed or resource use |

## Examples

```
feat(T-021): add hybrid retriever with reciprocal rank fusion
fix(T-042): reject call report drafts with missing due dates
docs(spec): raise transcript upload limit to 800 KB
build(T-002): add postgres and aspire dashboard to compose
test(T-060): add eval harness for retrieval hit rate
chore: add gitignore and LF line-ending rules
```

## Splitting work into commits

- One commit per task, or per logical step within a task. Don't mix two tasks' work in one commit unless they can't be separated.
- A `logs/` entry goes in the same commit as the work it describes.
- Commit only when the user asks. Starting `/implement-spec` or `/implement` counts as asking: those skills commit each ticket, and `/implement-spec` also pushes them to its target branch: the current branch (normally `main`), or the branch named with `--branch` for a feature request or bug fix.
