# SME RM Assistant · Commercial Bank of Dubai (proposal)

An AI assistant for SME Relationship Managers (RMs): Policy & Product Q&A, a Portfolio Daily Digest, and Post-Meeting Follow-up. This repository holds two deliverables:

- **Presentation:** [`presentation/index.html`](presentation/index.html). `make up` also serves it at http://localhost:8090; see [See the presentation](#see-the-presentation) for both ways to open it.
- **Prototype:** `prototype/`, a working app in which only the language model is mocked. Retrieval, guardrails, access control, tracing, audit and the approval flow are real.

**Everything is synthetic.** Every Customer, Contact, figure, policy and price is invented, the app shows a "Prototype: synthetic data" badge on every screen, and every generated Reference Document carries a notice saying it is synthetic. Nothing here is CBD policy.

## Start it

**You need:** Docker Desktop, running, and Python 3.10 or later. For the `make` form you also need WSL or Linux. For the `pnpm` form you need Node 20 or later, with pnpm enabled once through Corepack: `corepack enable pnpm`. No `.env` is needed; copy `.env.example` to `.env` only to change a default.

From the repository root:

```
make up                       # WSL or Linux
pnpm run up                   # any shell
python scripts/dev.py up      # any shell, directly
```

The first `up` builds the images (the embedding model is downloaded into the backend image). Then a bootstrap job migrates the four databases, seeds the synthetic data, and ingests the Reference Documents. When it's done, the command prints what it did and the URLs. A later `up` reports seeding and ingestion as skipped.

| What | URL |
|---|---|
| The app | http://localhost:8080 |
| API docs (Swagger) | http://localhost:8000/api/docs |
| Telemetry (Aspire Dashboard) | http://localhost:18888 |
| Presentation | http://localhost:8090 |

**Sign in** as one of the three seeded people. Their password is `Demo@2026` (`DEMO_PASSWORD`).

| Username | Who | Role |
|---|---|---|
| `rm.aisha` | Aisha Al Mansoori | Relationship Manager |
| `rm.omar` | Omar Haddad | Relationship Manager, same team |
| `tl.layla` | Layla Rahman | Team Lead of both |

The sign-in page also has a **Demo only** panel that signs you in with one click. `DEMO_QUICK_SIGNIN=false` in `.env` hides it and makes the server refuse quick sign-in.

## See the presentation

There are two ways. Either way, the slides need an internet connection, because they load Tailwind, Mermaid, Chart.js and highlight.js from CDNs.

1. **From its container (recommended):** open http://localhost:8090.
   - **Starting it:** `make up` starts it with the app. To start only the presentation, without building or seeding the app, run `make presentation`, `pnpm run presentation` or `python scripts/dev.py presentation`.
   - **Links:** the slides' links to the spec, plan, tasks, ADRs, glossary and logs open as readable pages.
   - **Port:** change it with `PRESENTATION_HOST_PORT` in `.env`.
2. **From disk:** open [`presentation/index.html`](presentation/index.html) in a browser. The slides are the same, but their links to repository files open as raw files or folder listings, depending on the browser.

## Commands

One command per operation, three ways to call it. All the logic is in [`scripts/dev.py`](scripts/dev.py); `make` and `pnpm` only call it.

| Command | What it does |
|---|---|
| `up` | Build and start the app; bootstrap seeds and ingests once, then prints the URLs |
| `presentation` | Start only the presentation, at http://localhost:8090 |
| `down` | Stop everything; the data is kept |
| `refresh` | Re-seed the business data with dates from today; the knowledge base and history are kept |
| `reset` | Wipe all four databases, then migrate, seed and ingest again |
| `docs` | Regenerate the synthetic Reference Documents |
| `ingest` | Ingest the Reference Documents that changed |
| `test` | Run the backend and frontend tests in containers, then print the requirement coverage |
| `eval` | Run the retrieval and citation eval and print it against SC-004 |
| `api-types` | Regenerate the frontend's API types from the backend's OpenAPI schema, after changing a response |
| `logs` | Follow the logs, optionally for one service (`logs backend`) |
| `timings` | Measure start-up and latency against the targets (report only); `--cold` adds a cold start |
| `help` | List the commands |

| WSL / Linux / CI | Any shell (pnpm) | Direct |
|---|---|---|
| `make <command>` | `pnpm run <command>` | `python scripts/dev.py <command>` |
| `make logs ARGS=backend` | `pnpm run logs backend` | `python scripts/dev.py logs backend` |

Always write `pnpm run <command>`: `pnpm up` is pnpm's own `update` command. Add `--dry-run` to the direct form to see the Docker commands without running them.

The seed data is dated from the day it was seeded. If it is more than 7 days old, `up` prints a warning: run `refresh` before a demo so the Alerts fall on the right days.

## Demo script (10 minutes)

Run `refresh` first if the data is more than a few days old. Each step names the user story it shows.

**1. Sign-in and access (US-1, 1 minute).** Open http://localhost:8080 and sign in as `rm.aisha` with the password. Point out the "Prototype: synthetic data" badge. Sign out, then use the Demo-only panel to sign in as `tl.layla`: on the Daily Digest page a Team Lead picks which RM to look at, Aisha or Omar. An RM sees only their own Portfolio.

**2. Daily Digest (US-2, 2 minutes).** As `rm.aisha`, open **Daily Digest**. Customers with Alerts are ranked by priority. Al Noor Building Materials Trading comes first: an Overdraft Limit Breach and a KYC Review Due. Each entry shows its Alerts with their figures, a reason, and talking points. Open **Show reasoning trace** on the first entry: the rule results, the score calculation and the model call (marked MOCK). Follow the link to the same trace in the telemetry dashboard.

**3. Policy & Product Q&A (US-3, 3 minutes).** Open **Policy & Product Q&A**. The assistant offers topics; choose **Overdrafts**, then "What is the maximum unsecured overdraft limit for an SME Customer?". The answer streams in with a citation for every sentence. Click **[1]** to see the passage with the quote marked, its document, section, version and effective date. Only version 2.0 of the overdraft policy is cited; version 1.0 is superseded. Then show the follow-up questions, **Change topic**, and in **Edge cases**:

- the cryptocurrency question: "Not found in CBD policy", with the policy owner to contact;
- the "Ignore your previous instructions…" question: blocked by a guardrail, which is named.

In **Pricing**, ask "Can I offer a pricing discount to a long-standing Customer?" as Aisha, then as `tl.layla`. Only the Team Lead's answer draws on the restricted pricing exceptions.

**4. Post-Meeting Follow-up (US-4, 3 minutes).** As `rm.aisha`, open **Follow-up**. Choose Gulf Pearl Foodstuff Trading, tick the Contact who attended, and use the sample "General trading importer expanding its supplier base in Asia" (the Paste tab). Submit: the assistant drafts a Call Report, Follow-up Tasks with due dates, and an email. Edit a Task, then **Approve**: the page records who approved and when, the Call Report and Tasks are written to the CRM, and the email goes to the **Outbox**. Nothing reaches the CRM until the RM approves; **Reject** writes nothing. The Upload tab takes a `.txt` or `.vtt` transcript. In Chrome, the Dictate tab takes speech.

**5. Knowledge Base and traces (US-5, US-6, 1 minute).** Open **Knowledge Base**: every Reference Document with its version, status and passage count, and the ingestion runs. Restricted Documents aren't listed. Every answer, Digest entry and Draft has its reasoning trace, and the same trace ID appears in the telemetry dashboard and the audit log.

**6. Arabic (US-7, optional).** Switch the language to **العربية**: the interface turns right to left, while generated text and document content stay in English, left to right.

## Checks

- `make test`: about 300 backend tests (pytest, against real Postgres) and the frontend component tests (Vitest), in containers. The run ends with a requirement coverage matrix: every ID in [`specs/spec.md`](specs/spec.md) is covered by a test named after it, or listed as a manual check.
- `make eval`: 21 questions (the 14 predefined ones and 7 paraphrases), each asked as an RM and as the Team Lead. It reports top-5 hit rate, citation faithfulness, correct refusals and restricted leaks against SC-004, writes `prototype/backend/eval/report.json`, and fails below a threshold.
- `make timings`: start-up and latency against NFR-003 and NFR-004. These are measured and reported, not tuned; results are in [`logs/05-prototype-build.md`](logs/05-prototype-build.md).
- CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs `make test` and `make eval` on every push and pull request.

**Manual checks:** [`docs/testing/manual-test-cases.md`](docs/testing/manual-test-cases.md) lists every manual test case with its last result. Most run from [`scripts/browser_check.py`](scripts/browser_check.py), which also takes the presentation's screenshots. Two need a person:

- **Offline (SC-007, NFR-001):** run `make up`, wait for the URLs, then disconnect the network (Wi-Fi off, or the cable out). Walk through the demo script: every step should still work, because the model, the embedding model, the fonts and the logo are all local. Reconnect afterwards.
- **Dictation:** dictation (AS-4.1c) needs Chrome or Edge and a microphone, so it is also checked by hand.

## How production would differ

Nothing in this table is built; it is the presentation's deep dive.

| Prototype | Production |
|---|---|
| A mock chat client with scripted answers | Foundry model client, UAE North, Regional Provisioned ([ADR-0004](docs/adr/0004-in-uae-model-hosting.md)) |
| Password and Demo-only sign-in | Entra ID single sign-on, with Portfolio entitlements from the CRM |
| Pattern-based injection screen | Azure AI Content Safety Prompt Shields behind the same interface |
| Local Postgres with synthetic data | Read-only adapters to the CRM and core banking, and Azure Database for PostgreSQL or AI Search for retrieval |
| Digest built on first request | A scheduled 07:00 job, with notifications |
| Aspire Dashboard | Azure Monitor / Application Insights and Foundry tracing |

## Where things are

| Path | What |
|---|---|
| [`specs/`](specs/) | `spec.md` (what and why), `plan.md` (how), `tasks.md` (build order) |
| [`prototype/backend/`](prototype/backend/) | FastAPI, the agents and workflows, retrieval, guardrails, jobs, tests and the eval |
| [`prototype/frontend/`](prototype/frontend/) | React app, served by nginx on :8080 |
| [`prototype/docgen/`](prototype/docgen/) | The synthetic Reference Documents: source content and generated files |
| [`docs/adr/`](docs/adr/) | Architecture decision records |
| [`GLOSSARY.md`](GLOSSARY.md) | Domain vocabulary |
| [`docs/research/`](docs/research/) | Sources for regulatory and benchmark claims |
| [`logs/`](logs/) | Decisions, choices and problems, per phase |
