---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
argument-hint: "A ticket path or number, e.g. .scratch/sme-rm-assistant/issues/01-t-002-compose-base.md or 01"
---

<!-- Adapted locally from mattpocock/skills: adds this repo's ticket statuses, logs and commit format; one agent does the work and the review inline. -->

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask. In this repo a bare number such as `07` means `.scratch/sme-rm-assistant/issues/07-*.md`. The ticket's `Task:` line names its section in `specs/tasks.md`, and its `Delivers:` line names the spec IDs in `specs/spec.md` and the plan sections in `specs/plan.md` that it implements. Read those sections, `GLOSSARY.md`, and the ADRs that touch the area.

If the ticket's `Status:` is not `ready-for-agent` or `in-progress`, or any ticket in its `Blocked by:` line is not `done`, stop and say so.

Do the work yourself, in this session: reading, implementing, debugging and reviewing. Use a subagent only for a small, fast lookup that changes nothing and whose answer fits in about 10 lines, such as one function's signature on a docs page or every call site of a symbol. The rules and examples are under "Helper subagents" in `.claude/skills/implement-spec/SKILL.md`.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end. Once T-007 exists, the full suite is `make test` (or `python scripts/dev.py test`). Before that, run the checks in the ticket's acceptance criteria.

Check every acceptance criterion yourself, and tick it in the ticket file only once you have seen it pass.

- **A criterion only a person can check** (a review, a manual browser check, a decision): if the ticket's `Human checks:` section says it doesn't block, log it as OPEN and carry on. Otherwise finish everything else, set `Status: ready-for-human`, and write the question under `## Comments` at the bottom of the ticket.
- **Something you can't get to work:** don't weaken the criterion. Log a PROBLEM or BLOCKER and report it.

Write the `logs/` entries as you go (`logs/README.md`; this phase's file is `logs/05-prototype-build.md`): a CHOICE for each engineering choice you make without asking, a PROBLEM for each thing that went wrong and how it was fixed, and a MILESTONE when the ticket is done. Update the phase header's status line.

Once done, set the ticket's `Status:` to `done` (unless it is `ready-for-human`) and commit your work to the current branch. Follow `docs/agents/commits.md`: one line, `<type>(<task ID>): <description>`, plus the co-author trailer. The ticket file and the `logs/` entries go in the same commit as the work. Don't push.

Then review your own diff, from the commit before your first commit, on the two axes of the `review-mp` skill: **Standards** and **Spec** (the ticket's acceptance criteria and `Delivers:` IDs). Do it yourself, without its subagents: read `.claude/skills/review-mp/SKILL.md` for the axes and the smell baseline, and keep the two sets of findings apart. Commit any fixes on top.

**Inside `/implement-spec`:** skip this review. `implement-spec` reviews all of the run's commits once, at the end of the run.
