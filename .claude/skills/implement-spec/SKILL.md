---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
argument-hint: "<spec path> <selection> [--branch <name>], e.g. specs/spec.md 01-06, or specs/spec.md 40 --branch fix/digest-order"
---

<!-- Adapted locally from mattpocock/skills. Changes: one agent gathers the context and implements
every ticket itself, one at a time (no implementer, merger or reviewer subagents; helpers only for
small lookups); it commits on the current branch unless --branch names one; every ticket is
committed and pushed; human checkpoints are parked as ready-for-human; the final review is done
inline on review-mp's two axes. Why: logs/05-prototype-build.md. -->

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

The issue tracker should have been provided to you (`docs/agents/issue-tracker.md`). If not, tell the user to run `/setup-matt-pocock-skills`. In this repo:

- the spec, plan and task breakdown are `specs/spec.md`, `specs/plan.md` and `specs/tasks.md`;
- the tickets are `.scratch/sme-rm-assistant/issues/NN-*.md`, one per task, each with `Task:`, `Blocked by:` and `Status:` lines;
- commit messages follow `docs/agents/commits.md`; implementation logs follow `logs/README.md`.

The goal is the selected tickets implemented on one **target branch**, pushed to GitHub after every ticket. There are two modes:

- **Current-branch mode** (no `--branch`): the target branch is the branch already checked out, normally `main`. Commits go straight onto it. No new branch and no PR. This is how the prototype is built, one run at a time.
- **Branch mode** (`--branch <name>`, for example `--branch fix/digest-order` or `--branch feat/csv-export`): the target branch is a new branch from `main`, with a draft PR the user merges. Use it for feature requests and bug fixes the user wants to review before they land. You never merge the PR.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. The **frontier** is every selected ticket whose `Status:` is `ready-for-agent` or `in-progress` and whose blockers are all `done`.

## One agent does the work

**You** gather the context and implement every ticket yourself, in this session. Don't hand a ticket, or any part of one, to a subagent. The context you build on one ticket (the code you wrote, the decisions you made, what broke) is what makes the next ticket right. A fresh subagent would have to rebuild all of it.

Work **one ticket at a time, in the main checkout**. Every ticket from T-002 on starts Docker Compose with fixed host ports (Postgres, the Aspire Dashboard on 18888, the frontend on 8080), and the gitignored `.env` exists only in the main checkout. Running in order also gives the one-commit-per-task history that `docs/agents/commits.md` asks for. When several tickets are on the frontier, take the lowest number first.

### Helper subagents: only for small, fast lookups

A subagent is allowed only when **all** of these hold:

- the job is a lookup or check that finishes in a minute or two, and its answer fits in about 10 lines;
- it reads at most a few files or pages;
- it changes nothing: no file edits, commits, Docker or Compose commands, or installs;
- it involves no design decision, and its answer doesn't need your context to be useful.

Good uses, best run in parallel in the background while you keep working:

- the current signature of one library function, or the latest version of a package or image tag, from its docs page or registry;
- every call site of a symbol across the repo;
- whether a URL, CDN asset or Docker image exists;
- the failing lines in one very long test or build log.

Never use one to implement, debug, research a topic across many sources, or review. Do those yourself. Give each helper a self-contained prompt with exact paths or URLs, and ask for the answer only, not a summary of what it read.

### Keeping context lean

- Read the spec, plan and task breakdown **by section** (grep for the IDs, then read with an offset and limit), not whole.
- Run long commands (test suites, `docker compose build`) with their output trimmed to the failures, or tailed.
- The repo, not your memory, is the state of the run: ticket `Status:` lines, `git log <run start>..HEAD`, and `logs/05-prototype-build.md`. After a context compaction, or when resuming, rebuild your picture from those three before going on.

## Steps

1. **Select and read.** The arguments are the spec path, then the selection: a ticket number range (`01-06`), a list (`40,42`), a track (`track-a`, matching the `Track:` line in each ticket), or `all`. Then, optionally, `--branch <name>`. `.scratch/sme-rm-assistant/runs.md` lists the planned runs. Read the selected ticket files to understand the task graph. If the selection is unclear, ask once before starting.

2. **Pre-flight.** Stop and tell the user if any of these fail:
   - the working tree is clean (`git status --porcelain` is empty), apart from `Status: in-progress` on a selected ticket that an interrupted run left behind;
   - `git fetch origin` works, and the current branch is not behind its upstream (`git status -sb`);
   - in current-branch mode, say which branch the run will commit to. If it isn't `main`, ask once before starting;
   - Docker is running (`docker info`), unless every selected ticket is docs-only;
   - in branch mode only, `gh` works. On Windows it is often not on the Git Bash PATH: use `"/c/Program Files/GitHub CLI/gh.exe"`.

3. **Set the target branch and record the run start.**
   - Current-branch mode: stay on the current branch.
   - Branch mode: if the branch exists locally or on `origin`, check it out and continue from its tip. Otherwise create it from an up-to-date `main`.

   Save `git rev-parse HEAD` as the **run start**. The review in step 7 starts from it.

4. **Gather the run's context, once.** Read `GLOSSARY.md`, the list of ADRs in `docs/adr/` (open those that touch the selected tickets), `specs/plan.md` §2–§4 (technical context, architecture and repository layout), `docs/agents/commits.md`, and the header and last few entries of `logs/05-prototype-build.md`. Skim the code the selected tickets build on: `git log --oneline -15` and the top-level layout of `prototype/`, if it exists. Research outside the repo (for example the Microsoft Agent Framework API) is yours to do too. Save anything worth keeping under `docs/research/`, so later runs and the presentation can cite it.

5. **Loop over the frontier.** For the lowest-numbered frontier ticket:
   1. Set its `Status:` to `in-progress`.
   2. Call the Skill tool with `implement`, passing the ticket path, and follow it **here, in this session**. It gathers the ticket's own context (its section of `specs/tasks.md` and the spec and plan sections its `Delivers:` line names), builds it with `tdd`, writes the `logs/` entries, updates the ticket file and commits. Skip its review step: the review happens once per run, in step 7.
   3. Check the result. The commit is on the target branch, `git status` is clean, and the ticket's `Status:` is `done` or `ready-for-human`.
   4. Push: `git push -u origin HEAD`. If the push is rejected because the remote moved, run `git pull --rebase` and push again; never force-push. In branch mode, after the first push, open a **draft PR** into `main`. Its title is the branch name, and its body lists the selected tickets with checkboxes.
   5. Recompute the frontier, then repeat.

6. **Failures and human checkpoints.** Never wait for the user in the middle of the loop. Park the ticket and keep working the rest of the frontier.
   - **A ticket needs a person** (a decision, a review that blocks, a manual check): commit whatever is finished, set `Status: ready-for-human`, add the question under `## Comments` in the ticket, and log an OPEN or BLOCKER entry. Its dependants leave the frontier.
   - **You can't get a ticket to pass** (tests red, Done-when not met): log a PROBLEM, step back, and try one different approach. If that fails too, treat the ticket as needing a person, as above. Cap: **two approaches per ticket**. Don't weaken a criterion to make it pass.
   - **Three tickets parked in one run:** stop the loop and report.

7. **Review, yourself.** When the frontier is empty, review `git diff <run start>` on the two axes of the `review-mp` skill, **without its subagents**. Read `.claude/skills/review-mp/SKILL.md` for the axes and the smell baseline, then work through them one after the other:
   - **Standards:** the repo's documented standards (`docs/agents/*.md`, `GLOSSARY.md` terms, the ADRs, `specs/plan.md` conventions), plus the smell baseline, each smell as a judgement call.
   - **Spec:** for each selected ticket, its acceptance criteria and the spec IDs on its `Delivers:` line. Look for anything missing, anything not asked for, and anything that looks implemented but wrong.

   Read the diff as if someone else wrote it. Write the findings under `## Standards` and `## Spec`, kept apart. Fix every real one, and commit the fixes with the type that fits (`fix`, `refactor`, `test`) and the ticket ID as the scope. Push.

8. **Hand over.** Tell the user which tickets are done (with commit hashes), which are parked and their questions, and what the review found and fixed.
   - Branch mode: also rewrite the PR body with the same summary, post the review findings as a PR comment, and mark the PR ready for review. The user merges it; suggest **Rebase and merge** to keep one commit per ticket.
   - Both modes: update `.scratch/initial-history/commit-plan.md` if the history changed direction.

## Running unattended

Starting `/implement-spec` counts as the user asking for its commits and pushes to the target branch (`docs/agents/commits.md`). In current-branch mode that branch is normally `main`. Nothing else is outward-facing. Don't change GitHub settings, merge PRs, force-push, rewrite history, or push to any branch other than the target.
