# Tasks: SME RM Assistant

| | |
|---|---|
| **Status** | Approved 2026-12-09 |
| **Date** | 2026-12-09 |
| **Implements** | [`spec.md`](./spec.md) (what) · [`plan.md`](./plan.md) (how) |
| **Order of work** | Track P (presentation) first, then Track A–F (prototype), then P-09 (screenshots), as agreed in design review |

## How to read this

- **ID:** `T-0xx` for the prototype and `P-0x` for the presentation. IDs are stable. Gaps are intentional, so tasks can be added later without renumbering.
- **Deps:** tasks that must be finished first.
- **[P]:** can run in parallel with the other [P] tasks in the same phase once their deps are met.
- **Delivers:** the spec IDs the task implements. A task's tests are named after these IDs (plan §11).
- **Done when:** the check that closes the task. Every finished task adds a MILESTONE entry to `logs/`, plus PROBLEM, BLOCKER or CHOICE entries as they come up (`AGENTS.md`).
- **Not tuned:** performance targets are measured in T-063 only, and no task optimises for them (NFR-003, NFR-004).

---

## Track P: Presentation (`presentation/index.html`)

A single local HTML file. Tailwind, Mermaid and Chart.js come from CDNs. The sidebar holds the four sections and tabs sit under each one, as agreed in design review. It's written for a tech manager: sections 1–3 explain the concepts, and section 4 goes deep.

### P-01 Shell, navigation and branding
**Deps:** — · **Delivers:** the navigation structure from design review
- One HTML file with the sidebar (Overview, 1 Business Problem & Use Cases, 2 Solution Architecture, 3 Delivery Approach, 4 Technical Deep Dive) and tabs inside each section, in plain JavaScript. The current section and tab are kept in the URL hash, so a link can open a specific tab.
- CBD logo, teal `#006E7D` theme, and a "Proposal: synthetic figures" note in the footer.

**Done when:** every section and tab can be reached by clicking and by URL hash, and Mermaid and Chart.js render a test diagram and chart.

### P-02 Section 1: Business problem and use cases
**Deps:** P-01 · **Delivers:** brief §1
- Tabs:
  - **The RM's Day Today:** where an RM's time goes, as a Chart.js chart
  - **Policy & Product Q&A**
  - **Daily Digest**
  - **Post-Meeting Follow-up:** like the two tabs above, it covers the problem, how the assistant helps, a Mermaid flow and an example
  - **Business Benefits:** sliders for number of RMs, hours saved and adoption, a live chart, and 2–3 cited benchmarks from `docs/research/uae-context.md`
- Uses the vocabulary in `GLOSSARY.md`.

**Done when:** each use case tab answers what problem it solves, how the assistant helps and what it's worth, and the benefits chart updates as the sliders move.

### P-03 Section 2: Solution architecture
**Deps:** P-01 · **Delivers:** brief §2
- Tabs:
  - **High-level Architecture:** Mermaid, from plan §3, with production components
  - **Data Sources & Integrations:** CRM, core banking, the document repository, the news feed, email and calendar, with how each is reached and what the assistant may read or write
  - **AI/LLM Components:** Foundry models, MAF agents and workflows, embeddings, guardrails, evaluation
  - **RAG & Agent Patterns:** one flow per use case
  - **Security & Access Control:** Entra ID, Portfolio entitlements, document access levels, personal-data masking, data residency under CBUAE Art. 6 (ADR-0004), and the audit log

**Done when:** every bullet of brief §2 has its own tab, and every factual claim matches the research notes or an ADR.

### P-04 Section 3: Delivery approach
**Deps:** P-01 · **Delivers:** brief §3
- Tabs:
  - **Roadmap:** Discovery → Pilot → Scale, as a Chart.js timeline, with a proposed pilot size and durations
  - **Risks & Mitigations**
  - **Success Metrics:** adoption, time saved, quality and risk KPIs, with targets
  - **Prototype & Spec:** what the prototype shows, with relative links to `../specs/spec.md`, `plan.md` and `tasks.md`
  - **How it was built:** the life cycle, drawn from `logs/`
- Pilot size, durations, KPI targets and risks are Claude's drafts, marked for the user's review.

**Done when:** brief §3 is fully covered and the spec links open from the file.

### P-05 Section 4: Technical deep dive
**Deps:** P-01 · **Delivers:** brief §4
- Tabs:
  - **Design Decisions:** ADR-0001 to ADR-0004, summarised
  - **Technology Choices & Trade-offs:** a table, including the alternatives that were rejected
  - **Hallucination Controls:** grounding, citation checks, the relevance refusal, schema checks, and the "drafts only" rule
  - **Evaluation:** offline eval set, metrics, a release gate, and human review
  - **Monitoring:** OpenTelemetry, Foundry tracing, Azure Monitor, drift and quality dashboards
  - **Governance:** the CBUAE 2026 AI guidance expectations mapped to controls, model inventory, Arabic and English disclosures, and human review
- Include short code snippets: the mock or real chat-client seam, a tool definition, and a citation-verified answer schema.

**Done when:** a tech manager could ask "how do you stop hallucination?", "how do you evaluate it?", "how is it monitored?" or "who's accountable?" and each has a tab with a concrete answer.

### P-06 Overview, polish and review
**Deps:** P-02 to P-05
- An Overview landing page with a one-screen summary and a map of the sections.
- A consistency pass: glossary terms, figures matching the research notes, no claims beyond the ADRs or the research, and print or PDF styling.
- The user reviews it, and changes are applied.

**Done when:** the user approves the presentation.

### P-09 Prototype screenshots
**Deps:** T-066
- Capture the Digest, a Q&A answer with citations, Draft review, the reasoning trace and the Aspire Dashboard. Add them to the "Prototype & Spec" tab.

**Done when:** the screenshots are embedded from `presentation/assets/`, stored next to the HTML file with relative paths.

---

## Track A: Foundations

### T-001 Repository scaffold and command runner
**Deps:** — · **Delivers:** FR-141 (skeleton), R-5, R-7, R-8
- Root: `.gitattributes` (LF for `Makefile`, `*.py`, `*.mjs`, `*.sh`, `Dockerfile`), `.editorconfig`, `.env.example` (plan §9.3), `.gitignore`, a README stub.
- `scripts/dev.py`: command parsing, `help`, and stub commands that call `docker compose`.
- `Makefile`: targets that run `python3 scripts/dev.py <target>`, with `ARGS=` passed through.
- `package.json`: `packageManager: pnpm@<pinned>`, with scripts that run `node scripts/dev.mjs <command>`.
- `scripts/dev.mjs`: finds Python (`python3`, then `python`, then `py -3`), forwards arguments with live output, and returns the same exit code.

**Done when:** `make help` works in WSL, `pnpm run help` works in PowerShell after `corepack enable pnpm`, and `python scripts/dev.py help` works. All three print the same list.

### T-002 Compose base: Postgres and the telemetry dashboard
**Deps:** T-001 · **Delivers:** FR-140 (partial), NFR-005, C-4
- `docker-compose.yml` with the `app` profile: `postgres` (`pgvector/pgvector:pg16`, named volume, health check) and `aspire-dashboard`.
- `prototype/infra/postgres/init/01-databases.sql` creates `crm`, `core_banking`, `knowledge`, `assistant` and their `*_test` twins, the `vector` extension, and the roles `app_rw` and `job_admin`.

**Done when:** `make up` starts both services, `psql` lists all 8 databases with `vector` installed, and the dashboard opens at `:18888`.

### T-003 Spike: Microsoft Agent Framework
**Deps:** T-002 · **Delivers:** R-1, and confirms FR-036 and FR-120 can be built · **Timebox:** half a day
- In `prototype/backend/spikes/maf_spike.py`, build a minimal custom **mock chat client** that:
  1. answers with streaming
  2. emits a function call that an agent tool executes
  3. runs inside a two-step **workflow** with a **human-in-the-loop pause**
  4. saves the paused workflow to Postgres through a custom **checkpoint storage**, survives a process restart, and resumes
  5. emits OpenTelemetry spans that show up in the Aspire Dashboard
- Pin the MAF package versions, and record the real class and function names in `logs/05-prototype-build.md`.

**Done when:** all five behaviours work, or the fallback in plan R-1 is chosen and logged as a DECISION, with the user told.

### T-004 Backend skeleton
**Deps:** T-002, T-003 · **Delivers:** NFR-001, NFR-006 (base), C-3
- uv project (`pyproject.toml`, `uv.lock`).
- `app/main.py`, `config.py` (pydantic-settings), one async engine per database, `GET /api/health`, OpenTelemetry setup, and the standard error shape.
- Multi-stage Dockerfile: `base`, `models` (downloads the fastembed model), `runtime` and `test`.
- Add the `backend` service to Compose.

**Done when:** `/api/health` reports all four databases OK, a request appears as a trace in the Aspire Dashboard, and the image runs with networking disabled.

### T-005 Migrations, roles and the insert-only audit table
**Deps:** T-004 · **Delivers:** FR-061 (storage), NFR-005
- One Alembic environment per database, with the initial migrations for every table in plan §6.
- Grants for `app_rw`. A trigger and revoked privileges make `audit_events` insert-only.
- `jobs/migrate.py`, which applies only pending migrations.

**Done when:** migrations run on empty and up-to-date databases without error, and `UPDATE audit_events` as `app_rw` fails.

### T-006 [P] Frontend skeleton
**Deps:** T-001 · **Delivers:** NFR-007, FR-110 (scaffold), NFR-001 (frontend)
- Vite, React, TypeScript, Tailwind, shadcn/ui and react-router, with pnpm through Corepack.
- Wire up TanStack Query and react-i18next (`en`, `ar` stubs).
- App shell: CBD logo stored in `public/brand/`, navigation, a persistent "Prototype: synthetic data" badge, the language switch (sets `dir`/`lang`), and the user-menu placeholder.
- Dockerfile with `deps`, `build`, `nginx` (proxying `/api`) and `test` stages. Add the `frontend` service to Compose.

**Done when:** `make up` serves the shell at `:8080` with no requests to the internet (checked in the browser's network tab), and the language switch mirrors the layout.

### T-007 [P] Test harness and the requirement coverage report
**Deps:** T-004, T-005, T-006 · **Delivers:** FR-130 (infrastructure), FR-140 (`test` profile)
- pytest with pytest-asyncio and an httpx app client. Fixtures for the `*_test` databases (migrate and truncate), and fixtures that sign in as each identity.
- `tests/coverage_matrix.py` collects the IDs in test names and compares them with the IDs in `spec.md`.
- Vitest with React Testing Library.
- `tests-backend` and `tests-frontend` services, and `make test`.

**Done when:** `make test` runs a placeholder test in each suite and prints the coverage matrix, with every requirement shown as missing.

---

## Track B: Data and knowledge

### T-010 Synthetic data generators and scenarios
**Deps:** T-005 · **Delivers:** FR-100, FR-101, FR-103, NFR-002, spec §7.1
- `seed/` builds:
  - fixed UUIDv5 IDs from business keys
  - 3 users with argon2 hashes of `DEMO_PASSWORD`
  - about 14 hand-written scenario Customers covering every Alert Type at least twice, with at least 1 Customer that has 2 or more Alerts and at least 3 with no Alerts per RM
  - Faker filler Customers
  - Contacts, accounts, 120 days of transactions with injected unusual payments, Facilities, KYC Reviews, news items, and past Call Reports and Tasks
- Every date is `seed_day + offset`.

**Done when:** a unit test seeds twice with the same seed day and gets identical rows. A test on the seeded data confirms the §7.1 distribution.

### T-011 Seed, refresh, reset and bootstrap jobs
**Deps:** T-010 · **Delivers:** FR-102, FR-104, FR-105, FR-140, FR-141, AS-8.1, AS-8.1a, AS-8.2, AS-8.2a, AS-8.2b
- `jobs/seed.py`: does nothing when `seed_state` exists.
- `jobs/refresh.py`: re-seeds `crm` and `core_banking` from today, clears `digest_cache` and updates the marker. Knowledge and history are kept.
- `jobs/reset.py`: drops and recreates all four databases, then migrates, seeds and ingests.
- `jobs/bootstrap.py`: generate documents if missing → migrate → seed → `ingest --if-empty` → print the stale warning if the seed is older than `SEED_STALE_DAYS`.
- Compose: the `bootstrap` service with `backend` depending on its successful completion, plus the job services. Wire up `make up`, `make refresh` and `make reset`.

**Done when:** the first `make up` seeds and ingests, and the second prints "skipped" for both with unchanged row counts. `make refresh` changes dates but keeps the IDs and the Drafts. `make reset` restores the starting state. Changing the seed day to 8 days ago prints the warning.

### T-020 Reference Document content
**Deps:** — (can start at once) · **Delivers:** FR-073, FR-074, spec §7.2 and §8 (source facts)
- `docgen/content/RD-01.yaml` to `RD-12.yaml`: metadata, plus sections with the synthetic facts that every predefined answer needs. Overdraft v1 and v2 differ in limits. RD-10 is restricted. RD-12 contains the planted override line.
- Write the scripted answer quotes (used in T-042) alongside, so the quotes and the documents agree.

**Done when:** every PQ in spec §8 has its facts in the expected RD sections, and the user has looked through a sample of the content for plausibility.

### T-021 Document renderers and generation
**Deps:** T-020 · **Delivers:** FR-070, FR-071, FR-072, FR-075, NFR-007, R-3
- Jinja2 → Markdown (RD-10 to RD-12), `reportlab` → PDF (RD-01 to RD-05, `invariant=1`), and `python-docx` → DOCX (RD-06 to RD-09, fixed properties).
- The synthetic notice on every page or at the top, and a metadata header block in every file.
- `make docs`. Commit `docgen/output/`.

**Done when:** running generation twice produces identical files, or identical text if R-3's fallback applies, and every file opens in its native viewer showing the notice.

### T-022 Ingestion pipeline
**Deps:** T-021, T-004, T-005 · **Delivers:** FR-080, FR-081, FR-082, FR-083, FR-084
- `ingestion/` stages 1–8 (plan §5.10), `jobs/ingest.py` with `--if-empty`, ingestion-run and per-item records, and `make ingest`.
- New versions supersede old ones, the planted RD-12 line is quarantined, and a document that fails to parse is recorded and skipped.

**Done when:** ingesting from empty gives 12 documents (RD-01 Superseded) with passages and embeddings. A second run reports "12 unchanged". Editing one file re-ingests only that file. A corrupt test file is recorded as failed while the others still succeed. RD-12's planted line is quarantined.

### T-023 Hybrid retriever
**Deps:** T-022 · **Delivers:** FR-004, FR-022 (retrieval), FR-025
- `retrieval/hybrid.py`: filters in SQL (effective, allowed access level, not quarantined), full-text search top 20, vector search top 20, reciprocal rank fusion (k = 60) down to the top 5. It reports the best cosine similarity and the number of passages excluded for each reason.

**Done when:** unit tests confirm that fusion orders results correctly, a query about overdraft limits returns only v2 passages, an RM never gets RD-10 passages, and a Team Lead can.

---

## Track C: Shared platform

### T-030 Sign-in and sessions
**Deps:** T-005, T-010 · **Delivers:** FR-001, FR-006, FR-007, AS-1.1, AS-1.1a, AS-1.1b, AS-1.1c, AS-1.1d, AS-1.5
- `auth/`: argon2 checks, a sessions table, `HttpOnly`/`SameSite=Strict` cookies, idle expiry, `/auth/config`, `/auth/login`, `/auth/demo-login` (404 when switched off), `/auth/logout` and `/me`.
- Audit events for sign-in success and failure (with the method), and for sign-out.

**Done when:** the acceptance tests for every AS listed here pass, with quick sign-in both on and off.

### T-031 Access policy and adapters
**Deps:** T-030 · **Delivers:** FR-002, FR-003, FR-005, AS-1.2, AS-1.3, NFR-005
- The `Principal` dependency, `AccessPolicy` (plan §5.1), and `CrmAdapter`, `CoreBankingAdapter` and `KnowledgeAdapter`. Every read method checks the principal first.
- `/customers` and `/customers/{id}`.

**Done when:** RM A can't reach any of RM B's Customers through the API or an adapter call, each refusal is audited with no data returned, and a Team Lead can see both Portfolios.

### T-032 Trace recorder, audit writer and trace API
**Deps:** T-004, T-005 · **Delivers:** FR-060, FR-061, FR-062, NFR-006
- A per-request `TraceRecorder` in a context variable, saved to `assistant.traces`. The OpenTelemetry trace ID is used as the trace ID. An audit writer, and `GET /traces/{id}` with access checks.

**Done when:** a test request produces a saved trace, an audit row and a dashboard trace that all share one ID.

### T-033 Guardrails
**Deps:** T-032 · **Delivers:** FR-050, FR-051, FR-052, FR-053, FR-054, FR-055
- `guardrails/`: `PiiMasker` (Emirates ID, IBAN, UAE phone, email, with typed placeholders and restoring values), `InjectionScreen`, `CitationVerifier`, `RelevanceThreshold`, `SchemaValidator`, `AccessGuard`, and a pipeline that records results in the trace and audits blocks. Also the structured-output schemas from plan §5.13.

**Done when:** unit tests catch each pattern, let harmless phrases through, and block correctly. Every guardrail shows a pass or fail step in a trace.

### T-034 Mock chat client
**Deps:** T-003, T-032 · **Delivers:** FR-120, FR-121, FR-122, FR-123
- `llm/mock_client.py`, built from the spike: routing by `task` tag, streaming with configurable delays, emitting tool calls, and mock-labelled spans. `llm/factory.py` reads `LLM_PROVIDER`, and the `FOUNDRY_*` settings are documented but unused.
- The mock's output always passes through the guardrails.

**Done when:** an agent using the mock streams, calls a tool and returns schema-valid output, and the trace shows "MODEL (MOCK)".

---

## Track D: Use cases (backend)

### T-040 [P] Alert rules and scoring
**Deps:** T-031 · **Delivers:** FR-010, FR-011, FR-012, FR-013, NFR-002, spec §6
- `alerts/rules.yaml`, one pure rule per Alert Type, and `scoring.py` with the tie-breaks.

**Done when:** unit tests with hand-worked cases cover every severity band, the urgency factor, the exposure factor and the tie-break order. AS-2.3 passes on seeded data.

### T-041 Daily Digest workflow and API
**Deps:** T-040, T-034 · **Delivers:** FR-014, FR-015, FR-016, AS-1.4, AS-2.1, AS-2.2, AS-2.4, AS-2.5, AS-2.6, SC-002
- MAF workflow: `DetectAlerts` → `WriteReasons` (agent with narrative templates). Alerts pass through unchanged. `digest_cache`. `GET /digest?rm_id=` with the Team Lead check.

**Done when:** the US-2 acceptance tests pass, and changing the mock's narrative output can't change the Alerts or their order (an AS-2.4 test with a mock that tries to).

### T-042 [P] Policy & Product Q&A
**Deps:** T-023, T-033, T-034 · **Delivers:** FR-020, FR-021, FR-022, FR-023, FR-024, FR-026, FR-027, AS-3.1 to AS-3.8, SC-003
- The question catalogue and PQ-01 to PQ-14 scripts (for RM and Team Lead), a Q&A agent with the `search_reference_documents` tool, `GET /qa/questions`, `POST /qa/ask` (SSE) and `GET /qa/passages/{id}`.
- A consistency test: every scripted quote appears in its RD content and can be retrieved.

**Done when:** all 14 questions behave as spec §8 describes for both roles, including the refusal, the injection block, the version filter and the role filter.

### T-043 [P] Follow-up extraction
**Deps:** T-033, T-034 · **Delivers:** FR-031, FR-032, FR-033, FR-034, FR-035, AS-4.2, AS-4.3, AS-4.7
- MN-1 to MN-3 scripts with hashes of their normalised text, `llm/heuristics.py` (sentence classifier, `dateparser` relative to the meeting date, email template), and product linking from RD-06 to RD-09. `POST /followup/upload` (`.txt`/`.vtt`, 800 KB or less).

**Done when:** each sample gives its scripted Drafts, a free-form note gives sensible schema-valid Drafts with resolved dates, MN-3's Emirates ID and phone number are masked in the trace, and an upload over 800 KB is refused.

### T-044 Follow-up workflow, Drafts, approval and outbox
**Deps:** T-043, T-031 · **Delivers:** FR-030, FR-036, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, AS-4.4, AS-4.5, AS-4.6, AS-4.8, SC-006
- MAF workflow: `GuardInput` → `Extract` → `Normalise` → `AwaitDecision` (human-in-the-loop, Postgres checkpoint) → `Commit` or `Discard`.
- `drafts` and `draft_edits`, `/followup`, `/drafts`, approve and reject, and `/outbox`.
- `CrmAdapter.commit_followup`: one transaction, exactly once per `batch_id`, with a startup reconciler for half-done batches.

**Done when:**
- The US-4 acceptance tests pass.
- Restarting the backend while Drafts are pending leaves them resumable.
- The SC-006 test, which tries every route that writes, finds no way to write to CRM or the outbox without the owner's approval.
- A Team Lead gets 403 on approve and reject.

### T-045 [P] Knowledge Base API
**Deps:** T-022, T-031 · **Delivers:** FR-090, AS-6.1, AS-6.2, AS-6.3
- `GET /kb/documents` (restricted documents show their title only for an RM) and `GET /kb/ingestion-runs`.

**Done when:** the US-6 acceptance tests pass for both roles.

---

## Track E: Frontend

### T-050 Sign-in page and session handling
**Deps:** T-006, T-030 · **Delivers:** US-1 (UI), AS-1.1, AS-1.1a to AS-1.1d, AS-1.5
- Password form, the "Demo only" panel shown according to `/auth/config`, redirects for protected pages, the user menu with sign-out, and a message when a session expires.

**Done when:** both sign-in paths work, a wrong password shows the generic message, and the panel disappears when the switch is off.

### T-051 Daily Digest page
**Deps:** T-050, T-041 · **Delivers:** US-2 (UI), AS-1.4
- `DigestEntryCard`: Alert chips coloured by severity, the key figures, the reason, talking points and a trace button. A line counting Customers with no action. An RM selector for a Team Lead.

**Done when:** the seeded Digest shows correctly for both RMs and for the Team Lead.

### T-052 [P] Trace drawer
**Deps:** T-050, T-032 · **Delivers:** AS-5.1, AS-5.2 (link)
- Shared `TraceDrawer`: ordered steps with icons by type, guardrail pass or fail, retrieval scores and why passages were excluded, model steps marked **MOCK**, durations, and a link to the trace in the dashboard.

**Done when:** it opens from the Digest, Q&A and Follow-up and shows every step type.

### T-053 Q&A page
**Deps:** T-050, T-042, T-052 · **Delivers:** US-3 (UI), AS-3.1 to AS-3.3
- `QuestionPicker` grouped by topic, `AnswerStream` over SSE, `CitationPopover` (document, section, version, effective date), follow-up chips, and the refusal and block messages.

**Done when:** every predefined question can be clicked through in the UI with citations, follow-ups and traces.

### T-054 Follow-up, Drafts and Outbox pages
**Deps:** T-050, T-044, T-052 · **Delivers:** US-4 (UI), AS-4.1, NFR-008
- Customer and Contact pickers and the meeting date.
- `NotesInput` with Paste, Upload and Dictate tabs. Dictate uses the browser's speech recognition and is hidden when unsupported.
- `DraftEditor`: editable Call Report, Tasks and email, with Approve and Reject, read-only for a Team Lead.
- A list of pending Drafts and the Outbox page.

**Done when:** MN-1 runs end to end in the UI through approval to the Outbox, the reject path writes nothing, and dictation works in Chrome (checked by hand).

### T-055 [P] Knowledge Base page
**Deps:** T-050, T-045 · **Delivers:** US-6 (UI)
- Document table (type, format, version, status, access level, passage count) and the ingestion-run history.

**Done when:** it matches the API for both roles.

### T-056 Arabic, right-to-left layout and accessibility pass
**Deps:** T-051, T-053, T-054, T-055 · **Delivers:** FR-110, FR-111, AS-7.1, AS-7.2, AS-7.3, NFR-009
- Complete `ar.json`, check every page in RTL, keep generated content in `dir="ltr"` blocks, and keep the language choice across reloads.
- Keyboard navigation, visible focus and WCAG AA contrast on the main flows.

**Done when:** every page is fully translated and mirrors correctly, generated text stays left-to-right, and keyboard-only use of the main flows works.

### T-057 [P] Frontend component tests
**Deps:** T-051, T-053, T-054, T-056 · **Delivers:** FR-131
- Vitest tests for `DigestEntryCard`, `CitationPopover`, `DraftEditor` and the language switch.

**Done when:** they pass in `make test`.

---

## Track F: Quality, operations and handover

### T-060 Eval harness
**Deps:** T-042 · **Delivers:** FR-132, SC-004
- `eval/eval_set.yaml`: about 20 items, the predefined questions plus paraphrases, for each role, with the expected passage IDs.
- `run_eval.py` measures hit rate in the top 5, citation faithfulness, correct refusals and restricted-passage leaks. Results go to `eval_runs` and `report.json`, and the job exits non-zero below the thresholds.
- The `eval` profile and `make eval`.

**Done when:** `make eval` prints the metrics and fails when a threshold is lowered on purpose.

### T-061 Calibrate the relevance threshold
**Deps:** T-060 · **Delivers:** FR-024, FR-053, SC-004
- Use the eval results to set `QA_MIN_SIMILARITY` so that PQ-12 is refused and every answerable item is answered. Log the chosen value and the margin as a CHOICE.

**Done when:** SC-004 passes with the chosen threshold.

### T-062 Complete the acceptance tests and the coverage report
**Deps:** T-041 to T-045, T-057 · **Delivers:** FR-130, SC-005, SC-006, SC-003
- Fill the gaps the coverage report shows, and list the manual checks (AS-4.1c dictation, AS-8.5 offline).

**Done when:** `make test` is green and the coverage report shows every FR as covered or manual.

### T-063 Timings report (measured only)
**Deps:** T-062 · **Delivers:** NFR-003, NFR-004
- `make timings`: cold and warm `up`, and p50 and p95 for the Digest, the Q&A first token and Follow-up Drafts. Results are printed against the targets.

**Done when:** the numbers are recorded in `logs/05-prototype-build.md`, with any miss logged as a PROBLEM. No tuning is done.

### T-064 [P] CI workflow
**Deps:** T-062, T-060 · **Delivers:** FR-142
- `.github/workflows/ci.yml` (plan §13).

**Done when:** the workflow file passes `actionlint`, or a careful read if `actionlint` isn't available, and runs `make test` and `make eval`. It's activated when a remote exists.

### T-065 README and demo script
**Deps:** T-062 · **Delivers:** SC-001, NFR-007
- Prerequisites (Docker, WSL `make` or Corepack pnpm), the one-command start, all commands in their three forms, the demo password and quick sign-in switch, the URLs, the offline-check steps, and the plan §14 production differences.
- A 10-minute **demo script** that walks the US-1 to US-6 flows in order.

**Done when:** following the README from a fresh copy gets to a working demo.

### T-066 Final manual verification
**Deps:** T-063, T-065 · **Delivers:** SC-001, SC-007, AS-4.1c, AS-8.5
- A fresh clone, then `make up`, then the full demo script. Do it again with the network disconnected. Test dictation in Chrome, and both language modes.
- Log the results. Hand over to P-09.

**Done when:** every SC passes or has a logged PROBLEM that the user has seen.

---

## Dependency overview

```mermaid
flowchart LR
  P01[P-01..P-06<br/>Presentation] --> T001
  T001[T-001 Scaffold] --> T002[T-002 Compose base] --> T003[T-003 MAF spike] --> T004[T-004 Backend skeleton] --> T005[T-005 Migrations]
  T001 --> T006[T-006 Frontend skeleton]
  T005 --> T007[T-007 Test harness]
  T005 --> T010[T-010 Generators] --> T011[T-011 Seed jobs]
  T020[T-020 RD content] --> T021[T-021 Renderers] --> T022[T-022 Ingestion] --> T023[T-023 Retriever]
  T010 --> T030[T-030 Auth] --> T031[T-031 Access + adapters]
  T004 --> T032[T-032 Trace + audit] --> T033[T-033 Guardrails]
  T003 --> T034[T-034 Mock client]
  T032 --> T034
  T031 --> T040[T-040 Alert rules] --> T041[T-041 Digest]
  T034 --> T041
  T023 --> T042[T-042 Q&A]
  T033 --> T042
  T034 --> T042
  T033 --> T043[T-043 Extraction] --> T044[T-044 Follow-up + approval]
  T022 --> T045[T-045 KB API]
  T006 --> T050[T-050 Sign-in UI]
  T050 --> T051[T-051 Digest UI] & T052[T-052 Trace drawer] & T053[T-053 Q&A UI] & T054[T-054 Follow-up UI] & T055[T-055 KB UI]
  T051 & T053 & T054 & T055 --> T056[T-056 Arabic, RTL, a11y] --> T057[T-057 Component tests]
  T042 --> T060[T-060 Eval] --> T061[T-061 Threshold]
  T044 & T057 --> T062[T-062 Coverage] --> T063[T-063 Timings] & T064[T-064 CI] & T065[T-065 README]
  T063 & T065 --> T066[T-066 Final check] --> P09[P-09 Screenshots]
```

## Coverage check

Every FR, NFR and SC in `spec.md` is delivered by at least one task. This was checked by script against `spec.md` on 2026-12-09.

| Spec IDs | Tasks |
|---|---|
| FR-001–FR-007 | T-030, T-031 |
| FR-010–FR-016 | T-040, T-041 |
| FR-020–FR-027 | T-023, T-042 |
| FR-030–FR-036 | T-043, T-044 |
| FR-040–FR-045 | T-044 |
| FR-050–FR-055 | T-033 |
| FR-060–FR-062 | T-032 |
| FR-070–FR-075 | T-020, T-021 |
| FR-080–FR-084 | T-022 |
| FR-090 | T-045, T-055 |
| FR-100–FR-105 | T-010, T-011 |
| FR-110–FR-111 | T-006, T-056 |
| FR-120–FR-123 | T-003, T-034 |
| FR-130–FR-132 | T-007, T-057, T-060, T-062 |
| FR-140–FR-142 | T-001, T-002, T-007, T-011, T-064 |
| NFR-001–NFR-009 | T-004, T-006, T-010, T-021, T-031, T-032, T-054, T-056, T-063 |
| SC-001–SC-007 | T-041, T-042, T-044, T-060, T-061, T-062, T-065, T-066 |
