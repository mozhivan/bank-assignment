# Phase 00: Project setup

**Goal:** prepare the workspace and agent tooling before any design work.
**Outputs:** [`AGENTS.md`](../AGENTS.md), [`docs/agents/issue-tracker.md`](../docs/agents/issue-tracker.md), [`docs/agents/domain.md`](../docs/agents/domain.md)
**Status:** Done (2026-12-08)

**Summary:** Set up the engineering skills so that issues are local markdown and there is one glossary plus ADRs. The project has no git repository yet, so everything stays local.

---

### 2026-12-08 · RESEARCH · Starting state of the workspace
**By:** Claude · **Refs:** `ASSIGNMENT.md`

The folder held only the assignment brief and the installed skills. There was no git repository or remote, no `gh` CLI, no `CLAUDE.md` or `AGENTS.md`, and no glossary or ADRs.

### 2026-12-08 · DECISION · Issues are tracked as local markdown
**By:** User · **Refs:** [`docs/agents/issue-tracker.md`](../docs/agents/issue-tracker.md)

Issues and specs for working tickets live under `.scratch/<feature>/`. GitHub was ruled out for now because there is no repository and no `gh` CLI.

### 2026-12-08 · DECISION · Agent instructions go in `AGENTS.md`
**By:** User · **Refs:** [`AGENTS.md`](../AGENTS.md)

The repository had neither `CLAUDE.md` nor `AGENTS.md`, and the user chose `AGENTS.md` for the `## Agent skills` section.

### 2026-12-08 · CHOICE · One glossary and one ADR folder; triage labels skipped
**By:** Claude · **Refs:** [`docs/agents/domain.md`](../docs/agents/domain.md)

The project is a single bounded context, so it gets one `GLOSSARY.md` and one `docs/adr/` at the root. The `triage` skill isn't installed, so no triage labels were configured.

### 2026-12-08 · PROBLEM · The `grilling` skill was missing
**By:** Claude · **Refs:** `skills-lock.json`

`/grill-with-docs` needs both `grilling` and `domain-modeling`, but only `domain-modeling` was installed. Claude confirmed that `mattpocock/skills` provides `grilling`, and the user stopped the automated install. The user then installed it, and the design review ran with both skills.
