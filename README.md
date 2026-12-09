# SME RM Assistant · Commercial Bank of Dubai (proposal)

An AI assistant for SME Relationship Managers: Policy & Product Q&A, a Portfolio Daily Digest, and Post-Meeting Follow-up. This repository holds two deliverables:

- **Presentation:** [`presentation/index.html`](presentation/index.html). Open it in a browser (it loads Tailwind, Mermaid and Chart.js from CDNs).
- **Prototype:** `prototype/`, a working app where only the language model is mocked. Built task by task from [`specs/tasks.md`](specs/tasks.md); in progress.

All Customers, documents and figures are synthetic.

## Commands

One command per operation, three ways to call it. All the logic is in [`scripts/dev.py`](scripts/dev.py).

| WSL / Linux / CI | Any shell (pnpm) | Direct |
|---|---|---|
| `make <command>` | `pnpm run <command>` | `python scripts/dev.py <command>` |

Run `make help`, `pnpm run help` or `python scripts/dev.py help` for the list. Always write `pnpm run <command>`: `pnpm up` is pnpm's own `update` command, not ours.

**Prerequisites:** Docker Desktop (running), Python 3.10+, and for the pnpm form Node 20+ with pnpm enabled once through Corepack: `corepack enable pnpm`. Copy `.env.example` to `.env` only if you want to change a default.

## Where things are

| Path | What |
|---|---|
| [`specs/`](specs/) | `spec.md` (what and why), `plan.md` (how), `tasks.md` (build order) |
| [`docs/adr/`](docs/adr/) | Architecture decision records |
| [`GLOSSARY.md`](GLOSSARY.md) | Domain vocabulary |
| [`docs/research/`](docs/research/) | Sources for regulatory and benchmark claims |
| [`logs/`](logs/) | Decisions, choices and problems, per phase |

The full README with the demo script comes with task T-065.
