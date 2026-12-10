# 53: Remove unused development files from the repository

**Task:** housekeeping request (user, 2026-12-10) · **Track:** change · **Source:** the user's request; [`.scratch/initial-history/commit-plan.md`](../../initial-history/commit-plan.md), [`skills-lock.json`](../../../skills-lock.json)

**Delivers:** no spec IDs; a tidier repository for hand-over

**Blocked by:** 52 (the last ticket run, so the cleanup comes last and closes phase 06)

**Status:** done

## Why

- Some files were needed while the project was being set up and built, and nothing uses them now.
- The user wants them gone before hand-over.

## Kept, by the user's choice (2026-12-10)

- **AI logs:** everything in `logs/` stays, and existing entries aren't edited. The cleanup adds new entries only.
- **The work record:** the tickets in `.scratch/sme-rm-assistant/issues/` and `runs.md`.
- **Agent tooling:**
  - the skills that built the project: `domain-modeling`, `grilling`, `grill-with-docs`, `setup-matt-pocock-skills`, `implement`, `implement-spec`, `tdd`, `to-tickets`, `review-mp` and `research`
  - `AGENTS.md` and `docs/agents/`
- **Other files:**
  - `ASSIGNMENT.md`
  - `prototype/backend/spikes/maf_spike.py`
- **No dead-code scan** of the app.

## What to build

1. **Remove `.scratch/initial-history/`** (`commit-plan.md`, the plan for the first 19 commits).
   - `git log` is now the record of the history.
   - In `.claude/skills/implement-spec/SKILL.md`, drop the hand-over step "update `.scratch/initial-history/commit-plan.md` if the history changed direction".
2. **Remove the unused skills `retro` and `to-spec`**, folders and all.
   - First confirm that neither was used: no `logs/` entry, ticket or commit mentions running them. If either one was used, keep it and log why.
   - In `implement-spec`'s description, refer to the spec in `specs/spec.md` instead of `/to-spec`.
   - Remove their entries from `skills-lock.json`.
3. **Tidy `skills-lock.json`:**
   - Remove the `code-review` entry: it has no folder in `.claude/skills/`, and the repo's skills call `review-mp` instead (see `logs/05-prototype-build.md`).
   - After this, every entry has a folder, and every folder under `.claude/skills/` has an entry or is a local skill the repo made, such as `review-mp`. The file is still valid JSON.
4. **Check for dangling references:**
   - Run `git grep` for each removed path and name.
   - Outside `logs/`, fix every hit, or remove the line if it only pointed to the removed file.
   - Inside `logs/`, leave old entries as they are. Links there to removed files are history.
   - The new log entry (below) says where the files can still be found.
5. **Log it** in `logs/06-verification-and-demo-prep.md`:
   - a CHOICE entry listing each removed path and the commit before the removal, where it can still be read (for example `git show <sha>:.scratch/initial-history/commit-plan.md`)
   - a MILESTONE entry closing phase 06, as ticket 52 describes, if nothing else is open
   - phase 06 set to "Done" in `logs/README.md` and in the presentation's "How it was built" table

## Out of scope

- Local files that git already ignores, such as `.env`, `node_modules/`, `dist/`, `__pycache__/` and `eval/report.json`.
- Rewriting git history. The removed files stay readable in earlier commits.

## Acceptance criteria

- [x] `.scratch/initial-history/`, `.claude/skills/retro/` and `.claude/skills/to-spec/` are gone, or a log entry says why a skill was kept.
- [x] `skills-lock.json` lists exactly the installed upstream skills, with no `code-review`, `retro` or `to-spec` entries.
- [x] `git grep` finds no reference to a removed path outside `logs/`, and every file in `logs/` is unchanged apart from the new entries.
- [x] `make test` and CI still pass, and `/implement-spec` still reads its instructions without pointing to a removed file.
- [x] The log entry names every removed path and the commit where it can still be read.

## Human checks

None.

## Comments

**2026-12-10, Claude:**
- **Removed:** `retro` and `to-spec`, after confirming that neither was used. Each removed path can still be read at `ecf93cf` (CHOICE in `logs/06-…`).
- **`git grep` hits left in place:** this ticket and `runs.md` still name the removed paths. They're the work record of the cleanup, which you chose to keep, like `logs/`.
