# Implementation logs

A short, readable record of how this project was built: the decisions taken, the choices the engineer (Claude) made, and the problems and blockers along the way. There is one file per phase, so the full life cycle can be read in order or shown phase by phase.

## Phases

| # | Phase | File | Status |
|---|---|---|---|
| 00 | Project setup | [00-project-setup.md](./00-project-setup.md) | Done |
| 01 | Discovery & design review | [01-discovery-and-design.md](./01-discovery-and-design.md) | Done |
| 02 | Specification | [02-specification.md](./02-specification.md) | Done |
| 03 | Planning (`plan.md`, `tasks.md`) | [03-planning.md](./03-planning.md) | Done |
| 04 | Presentation | [04-presentation.md](./04-presentation.md) | Done |
| 05 | Prototype build | [05-prototype-build.md](./05-prototype-build.md) | In progress |
| 06 | Verification & demo prep | [06-verification-and-demo-prep.md](./06-verification-and-demo-prep.md) | In progress |

A phase file is created when its phase starts.

## Entry format

```md
### 2026-12-08 · DECISION · One-line headline
**By:** User | Claude · **Refs:** links to spec IDs, ADRs, files

One to three sentences: what happened and why it matters.
```

| Tag | Meaning |
|---|---|
| **DECISION** | Settled by the user. |
| **CHOICE** | An engineering choice Claude made without asking. Records the alternative considered. |
| **RESEARCH** | A fact established from sources, with its confidence. |
| **PROBLEM** | Something went wrong and was handled. Records the cause and the fix. |
| **BLOCKER** | Progress is stopped. Stays open until a later entry resolves it. |
| **OPEN** | Waiting on someone, usually a review. |
| **MILESTONE** | A phase output is finished. |

## Rules

- Add new entries at the bottom of the phase file. Never rewrite past entries; correct one with a new entry that refers back to it.
- Keep entries short. Link to the artifact rather than copying it.
- Use the vocabulary in [`GLOSSARY.md`](../GLOSSARY.md).
- Each phase file opens with a short header (goal, outputs, status, summary). Update the header as the phase progresses.
