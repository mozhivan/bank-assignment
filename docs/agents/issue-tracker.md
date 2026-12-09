# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files in `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## The SME RM Assistant tickets

The prototype's spec, plan and task breakdown stay in `specs/` (`spec.md`, `plan.md`, `tasks.md`). Its tickets are in `.scratch/sme-rm-assistant/issues/`: one per task that wasn't done when the breakdown was split, numbered in dependency order. `.scratch/sme-rm-assistant/runs.md` lists the `/implement-spec` runs that build them: prototype runs commit to `main`, and feature requests and bug fixes run on their own branch with `--branch`.

Each ticket has these lines near the top:

| Line | Values |
|---|---|
| `**Task:**` | The ID in `specs/tasks.md` (`T-002`, `P-09`). Commit scopes use this ID. |
| `**Track:**` | `track-a` … `track-f` or `track-p` for the prototype; `change` for feature requests and bug fixes (tickets 40 on) |
| `**Delivers:**` | Spec IDs, copied from `tasks.md` |
| `**Blocked by:**` | Ticket numbers and task IDs, or "None (can start immediately)" |
| `**Status:**` | `ready-for-agent` → `in-progress` → `done`; or `ready-for-human` when a person must decide, review or check something; `wontfix` |

**Closing work:** a ticket is closed by setting `Status: done` and ticking its acceptance criteria, in the same commit as the work. A ticket is unblocked when every ticket in its `Blocked by:` line is `done`. `specs/tasks.md` stays the approved plan; it isn't updated as tickets close.

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.
