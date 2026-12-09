---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
argument-hint: "<spec path> <selection>, e.g. specs/spec.md 01-06 (a ticket range, a track such as \"track-a\", or \"all\")"
---

<!-- Adapted locally from mattpocock/skills. Changes: tickets run one at a time in the main
checkout (no worktrees, no merger subagent), every ticket is committed and pushed, human
checkpoints are parked as ready-for-human, and the final review uses review-mp. Why: logs/05-prototype-build.md. -->

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you (`docs/agents/issue-tracker.md`). If not, tell the user to run `/setup-matt-pocock-skills`. In this repo:

- the spec, plan and task breakdown are `specs/spec.md`, `specs/plan.md` and `specs/tasks.md`;
- the tickets are `.scratch/sme-rm-assistant/issues/NN-*.md`, one per task, each with `Task:`, `Blocked by:` and `Status:` lines;
- commit messages follow `docs/agents/commits.md`; implementation logs follow `logs/README.md`.

The goal is the selected tickets implemented on a single **integration branch** that is pushed to GitHub after every ticket, with a draft PR the user merges. You never merge it.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. The **frontier** is every selected ticket whose `Status:` is `ready-for-agent` and whose blockers are all `done`.

Delegate all hands-on work, including debugging, to subagents, each started with a fresh context window.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the ticket file, the spec and plan sections it names, research notes, and previous commits. Don't duplicate information already available via pointers.

## Why tickets run one at a time

Run **one implementer subagent at a time, in the foreground, in the main checkout**. Do not use worktrees, and do not run implementers in parallel. Every ticket from T-002 on starts Docker Compose with fixed host ports (Postgres, the Aspire Dashboard on 18888, the frontend on 8080), and the gitignored `.env` exists only in the main checkout. Running in order also gives the one-commit-per-task history that `docs/agents/commits.md` asks for. When several tickets are on the frontier, take the lowest number first.

## Steps

1. **Select and read.** The arguments are the spec path, then the selection: a ticket number range (`01-06`), a track (`track-a`, matching the `Track:` line in each ticket), or `all`. `.scratch/sme-rm-assistant/runs.md` lists the planned runs. Read the selected ticket files and `specs/tasks.md` to understand the task graph. If the selection is unclear, ask once before starting.

2. **Pre-flight.** Stop and tell the user if any of these fail:
   - `git status --porcelain` is empty (a clean tree);
   - `git fetch origin` works and `main` is not behind `origin/main`;
   - Docker is running (`docker info`), unless every selected ticket is docs-only;
   - `gh` works. On Windows it is often not on the Git Bash PATH: use `"/c/Program Files/GitHub CLI/gh.exe"`.

3. **Create the integration branch** from `main`: `impl/<selection>`, for example `impl/01-06` or `impl/track-a`. Use the branch name given in `runs.md` when the run is listed there. If that branch already exists from an earlier run, check it out and continue from its tip.

4. **(Optional) Explore.** Use an **exploration subagent** only when a ticket needs research outside the repo (for example the Microsoft Agent Framework API). It saves its notes under `docs/research/` so later subagents and the presentation can cite them.

5. **Loop over the frontier.** For the lowest-numbered frontier ticket:
   1. Set its `Status:` to `in-progress`.
   2. Start a fresh **implementer subagent** with the ticket path and these instructions:
      - Call the Skill tool with `implement`, passing the ticket path. That skill builds the ticket with `tdd`, writes the `logs/` entries, updates the ticket file and commits. Tell it that it runs inside `/implement-spec`, so it skips its own review.
      - Do not push, do not open PRs, and do not start other tickets.
      - Report back in at most five lines: the commit hashes, whether every acceptance criterion is checked, and anything the user must see.
   3. Check the report against the repo. The commit must exist on the integration branch, `git status` must be clean, and the ticket's `Status:` must be `done` or `ready-for-human`.
   4. Push: `git push -u origin HEAD`. After the first push, open the **draft PR** into `main`. Its title is `impl: <selection>`, and its body lists the selected tickets with checkboxes.
   5. Recompute the frontier, then repeat.

6. **Failures and human checkpoints.** Never wait for the user in the middle of the loop. Park the ticket and keep working the rest of the frontier.
   - **A ticket needs a person** (a decision, a review that blocks, a manual check): the implementer commits whatever is finished, sets `Status: ready-for-human`, adds the question under `## Comments` in the ticket, and logs an OPEN or BLOCKER entry. Its dependants leave the frontier.
   - **An implementer fails** (tests red, Done-when not met): start one fresh implementer to retry, pointing it to the failure. If the retry also fails, treat the ticket as needing a person, as above. Cap: **two tries per ticket**.
   - **Three tickets parked in one run:** stop the loop and report.

7. **Review.** When the frontier is empty, call the Skill tool with `review-mp`, with `main` as the fixed point and `specs/spec.md` plus the selected tickets as the spec. Fix every real issue it raises in a single fresh implementer subagent. Its commits use the type that fits (`fix`, `refactor`, `test`) with the ticket ID as the scope. Push.

8. **Hand over.** Rewrite the PR body: done tickets, parked tickets with their questions, and the review summary. Post the review reports as a PR comment and mark the PR ready for review. Tell the user what's ready and what's parked, and ask them to merge with **Rebase and merge**, which keeps one commit per ticket on `main`. Then update the table in `.scratch/initial-history/commit-plan.md` if the history changed direction.

## Running unattended

Starting `/implement-spec` counts as the user asking for its commits and pushes (`docs/agents/commits.md`). Nothing else is outward-facing. Don't change GitHub settings, merge, force-push or touch `main`.
