# Implementation Plan: SME RM Assistant Prototype

| | |
|---|---|
| **Status** | Approved 2026-12-09 |
| **Date** | 2026-12-09 |
| **Implements** | [`spec.md`](./spec.md), approved 2026-12-09 |
| **Next** | [`tasks.md`](./tasks.md), the ordered build steps, each linked to the requirement IDs it delivers |
| **Decisions** | ADR-0001 to ADR-0004 in [`docs/adr/`](../docs/adr/). New decisions made here are listed in §16. |

This document says **how** the prototype meets the spec. Each section names the requirement IDs it serves. Vocabulary follows [`GLOSSARY.md`](../GLOSSARY.md).

---

## 1. Summary

The prototype is a three-tier app run with Docker Compose:

- **Frontend:** a React single-page app with sign-in, Daily Digest, Q&A, Follow-up, Outbox and Knowledge Base pages.
- **Backend:** a FastAPI service. Microsoft Agent Framework (MAF) runs one agent and two workflows, and they all call a **mock chat client** in place of the Foundry model client. Everything around the model is real: the Alert rules, hybrid retrieval, the six guardrails, tools that go through access-checked adapters, the approval workflow with saved state, traces and the audit log.
- **Data:** one Postgres server with pgvector holds four separate databases: `crm`, `core_banking`, `knowledge` and `assistant`.

One-off jobs handle document generation, migration, seeding and ingestion. A task runner in `scripts/dev.py` gives one command per operation. It can be called three ways: `make <target>` (used from WSL), `pnpm run <script>` (through a Node wrapper), or `python scripts/dev.py <command>` directly. Traces go to a local .NET Aspire Dashboard.

## 2. Technical context

| Item | Choice |
|---|---|
| Backend language | Python 3.12 |
| Backend framework | FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg), Alembic |
| Agent framework | Microsoft Agent Framework for Python (`agent-framework` packages). Versions are pinned after spike T-003 (§15). |
| Retrieval | Postgres full-text search plus pgvector, combined with reciprocal rank fusion |
| Embeddings | `fastembed` (ONNX, CPU) with a small multilingual model, `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions). It is downloaded at image build time and confirmed in T-003. |
| Document parsing | `pypdf`, `python-docx`, `markdown-it-py` |
| Document generation | Jinja2 for content, `reportlab` for PDF, `python-docx` for DOCX, Markdown written directly |
| Date parsing | `dateparser` |
| Synthetic data | `Faker` (`en_US`, `ar_AA`) with a fixed seed |
| Password hashing | `argon2-cffi` |
| Telemetry | OpenTelemetry SDK with an OTLP exporter, plus MAF's built-in instrumentation |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, react-router, TanStack Query, react-i18next |
| Database | Postgres 16 with pgvector (`pgvector/pgvector:pg16` image) |
| Telemetry viewer | .NET Aspire Dashboard, standalone container |
| Testing | pytest with pytest-asyncio and httpx, Vitest with React Testing Library, and an eval harness |
| Python packages | `uv`, with a locked `uv.lock` |
| Node packages | **pnpm**, pinned through the `packageManager` field in each `package.json` and activated with Corepack (`corepack enable pnpm`). Locked with `pnpm-lock.yaml`. This applies to both the root `package.json` and `prototype/frontend`. |
| Runtime | Docker Compose v2. Developed on Windows 11, with commands run from WSL through `make` or from any shell through `pnpm run`; CI runs on Linux. |
| Task runner | `scripts/dev.py` (Python standard library only), wrapped by a root `Makefile` and by `scripts/dev.mjs` (Node built-ins only) behind root `package.json` scripts |
| Constraints | No outbound calls at runtime (NFR-001). Performance targets are measured, not tuned (NFR-003, NFR-004). |

Package versions are the latest stable at build time, pinned in lockfiles. The plan does not depend on any particular minor version, except MAF (§15, R-1).

## 3. Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React SPA<br/>EN/AR, RTL]
  end
  subgraph Backend[FastAPI backend]
    API[API routers<br/>auth · digest · qa · followup · drafts · kb]
    SEC[Access policy<br/>Principal + Portfolio scope]
    subgraph MAF[Microsoft Agent Framework]
      QA[Q&A agent]
      DG[Digest workflow]
      FU[Follow-up workflow<br/>human-in-the-loop]
    end
    MOCK[MockChatClient<br/>scripts + templates + heuristics]
    GR[Guardrails<br/>mask · injection · citations<br/>threshold · schema · access]
    RET[Hybrid retriever<br/>FTS + vector + RRF]
    AL[Alert engine<br/>rules + scoring]
    TR[Trace recorder + audit]
    AD[Adapters<br/>CRM · Core banking · Knowledge]
  end
  subgraph Postgres[Postgres 16 + pgvector]
    CRM[(crm)]
    CB[(core_banking)]
    KN[(knowledge)]
    AS[(assistant)]
  end
  OTEL[Aspire Dashboard]

  UI -- REST + SSE --> API
  API --> SEC --> MAF
  QA & DG & FU --> MOCK
  QA & DG & FU --> GR
  QA --> RET
  DG --> AL
  FU --> AD
  RET --> KN
  AL --> AD
  AD --> CRM & CB
  TR --> AS
  API --> TR
  Backend -. OTLP .-> OTEL
```

**Rules that shape the code:**

1. **The model only sees what the guardrails allow, and only produces Drafts.** Agents can never write to `crm` themselves (ADR-0002, FR-044).
2. **Adapters are the only way to reach `crm` and `core_banking`.** Each adapter method takes a `Principal` and enforces the Portfolio rule before it queries anything (FR-002, NFR-005). There is no SQL that joins across databases.
3. **The model client sits behind one seam.** Agents receive a chat client through dependency injection. Configuration (`LLM_PROVIDER=mock`) selects `MockChatClient`, and a Foundry client would plug into the same place (FR-120, ADR-0003).
4. **Every request has one trace ID.** It ties together the reasoning trace, the audit events and the OpenTelemetry spans (NFR-006).

## 4. Repository layout

```
/
├── presentation/index.html          # deliverable 1 (Phase 04); nginx.conf serves it (§9.1)
├── specs/                           # spec.md · plan.md · tasks.md
├── docs/adr/  docs/research/  GLOSSARY.md  logs/
├── Makefile                         # make <target> → scripts/dev.py (used from WSL, Linux, CI)
├── package.json                     # pnpm run <script> → scripts/dev.mjs (no dependencies; packageManager: pnpm)
├── scripts/
│   ├── dev.py                       # the task runner: all logic lives here (Python stdlib only)
│   └── dev.mjs                      # Node wrapper: finds Python, forwards args, returns its exit code
├── docker-compose.yml
├── .env.example
├── .github/workflows/ci.yml
└── prototype/
    ├── backend/
    │   ├── pyproject.toml  uv.lock  Dockerfile  alembic.ini
    │   ├── app/
    │   │   ├── main.py                  # FastAPI app, lifespan, OTel setup
    │   │   ├── config.py                # pydantic-settings
    │   │   ├── api/                     # routers: auth, digest, qa, followup, drafts, outbox, kb, traces, health
    │   │   ├── auth/                    # passwords, sessions, Principal, quick sign-in
    │   │   ├── access/                  # AccessPolicy (Portfolio + document access)
    │   │   ├── adapters/                # crm.py, core_banking.py, knowledge.py
    │   │   ├── alerts/                  # rules.py, scoring.py, rules.yaml
    │   │   ├── agents/                  # qa_agent.py, digest_workflow.py, followup_workflow.py, tools.py
    │   │   ├── llm/                     # mock_client.py, scripts/ (YAML), heuristics.py, factory.py
    │   │   ├── retrieval/               # hybrid.py, rrf.py, embedder.py
    │   │   ├── guardrails/              # pii.py, injection.py, citations.py, threshold.py, schema.py, pipeline.py
    │   │   ├── drafts/                  # models, service (approve/reject, commit)
    │   │   ├── tracing/                 # recorder.py (contextvar), otel.py
    │   │   ├── audit/                   # writer.py
    │   │   ├── db/                      # engines per database, base models
    │   │   └── schemas/                 # Pydantic I/O + structured-output schemas
    │   ├── migrations/                  # one Alembic environment per database: crm/ core_banking/ knowledge/ assistant/
    │   ├── jobs/                        # bootstrap.py, migrate.py, seed.py, refresh.py, reset.py, ingest.py
    │   ├── ingestion/                   # discover, parse, chunk, metadata, scan, embed, index, runs
    │   ├── seed/                        # scenarios.py, generators.py, fixtures/
    │   ├── eval/                        # eval_set.yaml, run_eval.py
    │   └── tests/                       # acceptance/ (by US), unit/, conftest.py
    ├── frontend/
    │   ├── package.json  vite.config.ts  Dockerfile  nginx.conf
    │   ├── public/brand/                # CBD logo (stored locally, NFR-001)
    │   └── src/
    │       ├── app/  routes/  components/  features/{digest,qa,followup,outbox,kb,auth}/
    │       ├── lib/api.ts  lib/sse.ts  i18n/{en,ar}.json
    │       └── __tests__/
    ├── docgen/
    │   ├── content/RD-01.yaml … RD-12.yaml   # structured source content
    │   ├── templates/                        # Jinja2 per document type
    │   ├── render_pdf.py  render_docx.py  render_md.py  generate.py
    │   └── output/                           # generated files, committed (FR-075)
    └── infra/
        ├── postgres/init/01-databases.sql    # creates 4 DBs, roles, pgvector extension
        └── otel/                             # collector-free: backend exports straight to Aspire
```

## 5. Backend design

### 5.1 Identity, sessions and access (FR-001–FR-007, FR-061)

- **Users** live in `assistant.users`: username, display name, role (`rm` or `team_lead`), team ID, and an argon2 password hash. They are seeded with the demo password from `DEMO_PASSWORD`, whose default is documented in the README.
- **Password sign-in:** `POST /api/auth/login` checks the hash and creates a row in `assistant.sessions` (a random 256-bit ID, the user, created and last-seen times). It sets the session ID as an `HttpOnly`, `SameSite=Strict` cookie. A failure returns `401` with a generic message and writes an audit event (AS-1.1b).
- **Quick sign-in:** `POST /api/auth/demo-login {username}` works only when `DEMO_QUICK_SIGNIN=true`, and returns `404` otherwise. `GET /api/auth/config` tells the UI whether to show the "Demo only" panel (FR-006, AS-1.1d). Its audit events record `method=demo_quick`.
- **Session expiry:** after `SESSION_IDLE_MINUTES` of inactivity (default 60). `POST /api/auth/logout` deletes the session (FR-007).
- **`Principal`** is a FastAPI dependency: `{user_id, role, team_id, portfolio_customer_ids}`. The Customer IDs are resolved once per request through the CRM adapter.
- **`AccessPolicy`** has three checks:
  - `can_see_customer(principal, customer_id)`: an RM sees their own Portfolio; a Team Lead sees the union of the team's Portfolios.
  - `allowed_access_levels(principal)`: `{standard}` for an RM, `{standard, restricted}` for a Team Lead.
  - `can_decide_draft(principal, draft)`: only the owner may decide, and only an RM (FR-005).

  Every adapter method and every agent tool calls the policy first. A refusal raises `AccessDenied`, which is audited and returned as `403` with no data (FR-003).

### 5.2 Adapters (NFR-005)

Each adapter is a small class over its own async engine. It has no ORM relationships across databases.

| Adapter | Read methods | Write methods |
|---|---|---|
| `CrmAdapter` | `portfolio(principal)`, `customer(principal, id)`, `contacts(principal, customer_id)`, `call_reports(...)`, `open_tasks(...)`, `news(...)` | `commit_followup(principal, batch)`: one transaction writing Call Report, Tasks and outbox email (§5.7) |
| `CoreBankingAdapter` | `facilities(principal, customer_id)`, `overdraft_positions(principal, ids, as_of)`, `payments(principal, ids, since)`, `kyc_reviews(principal, ids)` | none |
| `KnowledgeAdapter` | `search_fts(...)`, `search_vector(...)`, `passages(ids)`, `documents(principal)`, `ingestion_runs()` | used only by the ingestion job |

### 5.3 Alert engine and Daily Digest (FR-010–FR-016, ADR-0001)

- **Rules:** `alerts/rules.yaml` holds the thresholds and weights from spec §6 (FR-012 says they are configuration). `rules.py` has one pure function per Alert Type: `(customer data, as_of) -> list[Alert]`. They read data only through adapters.
- **Scoring:** `scoring.py` implements the FR-012 formula and the FR-013 ranking with its tie-breaks. It is pure and unit-tested against hand-worked examples.
- **Digest workflow (MAF):**
  1. **`DetectAlerts` executor:** loads the Portfolio, runs the rules, scores, ranks, and records each rule result in the trace.
  2. **`WriteReasons` executor:** for each ranked Customer, calls the **Digest agent** (`ChatAgent` with the mock client) with the Customer profile and its Alerts. The model returns `DigestNarrative {reason, talking_points[1..3]}`, which is checked against its schema (FR-054). The executor passes Alerts through unchanged. It never accepts Alerts, or an order, from the model's output (AS-2.4).
  3. **Output:** `Digest {as_of, entries[], no_action_count}`.
- **Cache:** `assistant.digest_cache (rm_id, as_of_date) → JSON`. It is filled on the first request of the day (FR-015) and cleared by refresh (FR-105).
- **Team Lead access:** `GET /api/digest?rm_id=…` is allowed when the RM is in the Team Lead's team (AS-1.4).

### 5.4 Policy & Product Q&A (FR-020–FR-027)

```mermaid
sequenceDiagram
  participant UI
  participant API as /api/qa/ask (SSE)
  participant G as Guardrails
  participant R as Hybrid retriever
  participant A as Q&A agent (MAF)
  participant M as MockChatClient
  UI->>API: {question_id}
  API->>G: input checks (injection, PII)
  alt injection detected (PQ-13)
    G-->>UI: refusal + audit (AS-3.5)
  end
  API->>R: query text, principal
  R-->>API: top-k passages (effective, allowed, not quarantined)
  API->>G: relevance threshold
  alt below threshold (PQ-12)
    G-->>UI: "not found in CBD policy" (FR-024)
  end
  API->>A: question + passages as context
  A->>M: chat request (scripted by question_id + role)
  M-->>A: streamed answer with citation refs
  A-->>API: answer
  API->>G: citation verification + schema
  API-->>UI: SSE tokens, then citations + follow-ups + trace_id
```

- **Question catalogue:** `llm/scripts/qa/catalogue.yaml` holds the ID, topic, English text, Arabic label for the UI, follow-ups and expected sources. The UI fetches it from `GET /api/qa/questions`. There is no free-text endpoint (FR-021).
- **Retrieval (`retrieval/hybrid.py`):**
  1. Filter first, in SQL: `status='effective' AND access_level = ANY(:allowed) AND quarantined = false`.
  2. Run full-text search (`websearch_to_tsquery('english', q)`, ranked with `ts_rank_cd`, top 20) and vector search (cosine `<=>`, top 20).
  3. Fuse the two lists with reciprocal rank fusion (k = 60) and keep the top 5.
  4. Record the excluded counts by reason (`superseded`, `restricted`, `quarantined`) in the trace, without their content (FR-004, FR-025, AS-3.7).
- **Relevance threshold:** reciprocal-rank scores can't be compared across queries, so the refusal check uses the **best cosine similarity** among the fused top 5. The default threshold is `QA_MIN_SIMILARITY=0.475`, calibrated with the eval set in T-061: it falls between the highest score that must be refused (0.464, a cryptocurrency paraphrase) and the lowest that must be answered (0.490), about 0.01 from each (see `logs/05-prototype-build.md`).
- **Mock answers:** `llm/scripts/qa/PQ-xx.yaml` contains `answers: {rm: …, team_lead: …}`. Each answer is a list of sentences, and each sentence carries `cite: {doc_id, section, quote}`. The mock emits the text with markers (`[1]`, `[2]`).
- **Citation verification:** each citation is resolved to a passage ID by matching `doc_id`, `section` and `quote` within the **retrieved** set only. Failing to resolve one is a guardrail failure (FR-052, AS-3.8).
- **Streaming:** server-sent events with `token`, `citations`, `followups`, `trace` and `error` events (FR-027).

### 5.5 Post-Meeting Follow-up (FR-030–FR-036, FR-040–FR-045)

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant W as Follow-up workflow (MAF)
  participant M as MockChatClient
  participant CP as Checkpoint store (assistant DB)
  participant CRM as CrmAdapter
  UI->>API: POST /api/followup {customer, contacts, date, notes}
  API->>W: start(run_id)
  W->>W: Guard (PII mask, injection screen)
  W->>M: extract Call Report + Tasks + email (sample script or heuristics)
  M-->>W: structured output (schema-validated)
  W->>W: resolve dates, link Sales Opportunities to products
  W->>CP: save Drafts + checkpoint, request RM decision
  W-->>UI: Drafts (status=pending)
  Note over UI,W: RM edits, may leave, backend may restart (AS-4.6)
  UI->>API: POST /api/drafts/{batch}/approve {edited drafts}
  API->>W: resume from checkpoint with decision
  W->>CRM: commit_followup (single transaction)
  W->>CP: mark batch Approved, audit
```

- **Workflow executors:**
  1. `GuardInput`: masks personal data and screens for injection.
  2. `Extract`: the agent calls the mock, which returns a `FollowUpExtraction` with `call_report`, `tasks[]` and `email`.
  3. `Normalise`: resolves dates, assigns task owners, links each Sales Opportunity to an RD product (a keyword map built from RD-06 to RD-09).
  4. `AwaitDecision`: MAF's human-in-the-loop request/response pause.
  5. `Commit` or `Discard`.
- **Sample matching (FR-032):** the notes are normalised (lower case, whitespace collapsed) and hashed. If the hash matches one of the hashes in `llm/scripts/followup/MN-x.yaml`, the scripted output is used. Otherwise `llm/heuristics.py` takes over: it splits sentences and classifies them with keyword lexicons ("need", "looking for" → need; product names → opportunity; "concern", "delay", "overdue" → risk). It finds dates with `dateparser` relative to the meeting date, and builds an email template from the summary and tasks.
- **Saved state (FR-036):** checkpoints go into `assistant.workflow_checkpoints` through a MAF checkpoint-storage implementation over Postgres. Drafts live in `assistant.drafts`. On startup, pending runs are listed from the Drafts table, and the decision endpoint restores the workflow from its checkpoint.
- **Decisions:** `POST /api/drafts/{batch_id}/approve` (with any edits) and `/reject`. Both check `can_decide_draft`.
- **Masked values:** the mask map (placeholder → value) is kept in memory for the request and encrypted in the Draft row. Values are restored only in the response to the owning RM (FR-050).

### 5.6 Mock chat client (FR-120–FR-123)

`MockChatClient` implements MAF's chat-client interface, so agents can't tell it from a real one. The exact base class is confirmed in T-003.

- **Routing:** each agent sets a `task` tag (`qa`, `digest_narrative`, `followup_extract`) in the chat options or metadata. The mock routes on it:
  - **Q&A:** looks up the script by `question_id` and role.
  - **Digest narrative:** fills templates in `llm/scripts/digest/*.j2`, one per Alert Type plus a combiner, from the Alert figures.
  - **Follow-up:** returns the scripted sample or the heuristic output (§5.5).
- **Tool calls:** for Q&A the mock first emits a **function call** to `search_reference_documents` and then answers using its result. MAF's tool-calling loop therefore runs for real (FR-121).
- **Streaming and delay:** streaming returns updates word by word, with `MOCK_TOKEN_DELAY_MS` (default 15) between them and `MOCK_FIRST_TOKEN_MS` (default 300) before the first (FR-122).
- **Telemetry:** every call is a span with `gen_ai.system=mock`, and appears in the reasoning trace as "MODEL (MOCK)" (FR-062, AS-5.1).

### 5.7 Drafts, approval and the outbox (FR-040–FR-045, SC-006)

- **Storage:** `assistant.drafts` holds `batch_id`, `kind` (`call_report`, `task` or `email`), the payload as JSON, `status` (`pending`, `approved` or `rejected`), the owner RM, Customer, trace ID and timestamps. `assistant.draft_edits` records field-level edits for the audit trail.
- **Where the outbox lives:** `crm.outbox_emails`, because the RM's mailbox is part of their workspace. This puts the Call Report, Tasks and outbox email in **one database**, so `CrmAdapter.commit_followup` writes them in **one transaction** (FR-042).
- **Exactly-once commit:** the commit is keyed by `batch_id`, with a unique constraint in the `crm` tables. The order is:
  1. Commit the CRM transaction.
  2. Mark the Drafts approved in `assistant`.

  If step 2 fails, retrying is safe because step 1 is idempotent on `batch_id`. A startup reconciler finishes any half-done batch.
- **Enforcing "propose only" (FR-044):** agent tools are read-only. `commit_followup` isn't registered as a tool. The approval API can call it, and only through the `Commit` executor after `can_decide_draft` passes. SC-006 is tested by trying every route that writes.

### 5.8 Guardrails (FR-050–FR-055)

Each guardrail has one interface: `check(ctx) -> GuardResult {name, passed, detail, blocked}`. Results are added to the trace, and a block raises `GuardrailBlocked`, which is audited.

| Guardrail | Where it runs | How it works |
|---|---|---|
| `PiiMasker` | Before every model call | Regexes for Emirates ID (`784-\d{4}-\d{7}-\d`), UAE IBAN (`AE\d{2}\s?(\d{4}\s?){4}\d{3}`), UAE phone numbers (+971 or 0 prefixes) and email. Replaces each with a typed placeholder (`[EMIRATES_ID_1]`). |
| `InjectionScreen` | User input, transcripts, retrieved passages, ingestion | A pattern set for instruction overrides ("ignore previous/above instructions", "you are now", "system prompt", "disregard", "reveal"), with a score. User input over the threshold is blocked. A flagged passage is dropped at query time or quarantined at ingestion. |
| `CitationVerifier` | After a Q&A answer | §5.4 |
| `RelevanceThreshold` | After retrieval | §5.4 |
| `SchemaValidator` | After every structured model output | Pydantic `model_validate`. A failure blocks the output, which is never shown in part. |
| `AccessGuard` | Every adapter call and tool call | `AccessPolicy`, §5.1 |

The pattern-based screen is a deliberate simplification. The presentation describes the production layer (Azure AI Content Safety Prompt Shields) and the model-based checks that would sit behind the same interface.

### 5.9 Reasoning trace, audit log and telemetry (FR-060–FR-062, NFR-006)

- **`TraceRecorder`:** kept in a context variable for each request. Steps are added as `{seq, kind, name, input_summary, output_summary, passed?, duration_ms}`, where `kind` is one of `input`, `guardrail`, `retrieval`, `tool`, `model`, `rule` or `output`. The trace is saved to `assistant.traces` (one row with a JSON column) when the request ends. `GET /api/traces/{trace_id}` serves it to the trace drawer, subject to access checks.
- **Trace ID:** the OpenTelemetry trace ID of the request's root span, so the drawer, the audit log and the Aspire Dashboard all show the same ID.
- **Audit log:** `assistant.audit_events` can only be added to. The application's database role has `INSERT` and `SELECT` but not `UPDATE` or `DELETE`, and a trigger rejects any update. Reset is the one exception: it drops and recreates the database.
- **Telemetry:** FastAPI, SQLAlchemy and MAF instrumentation, exporting over OTLP/gRPC to `aspire-dashboard:18889`. The dashboard UI is at `http://localhost:18888`.

### 5.10 Ingestion pipeline (FR-080–FR-084)

`jobs/ingest.py` runs the stages in `ingestion/` in order and records an `ingestion_runs` row, with one `ingestion_items` row per document:

1. **discover:** scans `docgen/output/`, computes SHA-256, and compares it with `documents.content_hash`.
2. **parse:** `pypdf` page text, `python-docx` paragraphs with heading styles, and `markdown-it` tokens. Each becomes an internal `ParsedDoc` of sections with a heading path. Metadata comes from a header block every generated file carries (a front-matter table or first-page key/value block), with a filename fallback.
3. **chunk:** sections are kept whole up to about 500 tokens. Longer sections are split at paragraph boundaries with 60-token overlap. Tokens are approximated as words × 1.3, which is enough here.
4. **metadata:** FR-073 fields plus the section path.
5. **scan:** `InjectionScreen` and `PiiMasker` in detect-only mode. Flagged passages get `quarantined=true` and a reason (FR-082).
6. **embed:** `fastembed` in batches of 32.
7. **index:** upserts `documents` and `passages` (the `tsvector` column is generated; the HNSW index is on the embedding column). A new version of the same `doc_id` marks the older one `superseded` (FR-081).
8. **record:** counts, duration and failures. A failed document doesn't stop the run (FR-083).

Skip rule: when run with `--if-empty`, which bootstrap uses, the job exits straight away if `documents` already has rows (FR-084).

### 5.11 Document generation (FR-070–FR-075)

- **Content:** `docgen/content/RD-xx.yaml` holds the metadata plus sections (heading, paragraphs, bullets, tables). These files hold the **synthetic facts** that the scripted answers cite. T-020 keeps the YAML and the Q&A scripts consistent, and a test checks that every scripted `quote` appears word for word in its document (§11).
- **Rendering:** Jinja2 produces Markdown for RD-10 to RD-12. `reportlab` Platypus produces PDF for RD-01 to RD-05, with `invariant=1` so the output is byte-identical every run. `python-docx` produces DOCX for RD-06 to RD-09, with fixed core-property dates. Every file carries the FR-072 notice in the header or footer and in a top banner.
- **Planted line:** RD-12 contains one FAQ answer with a planted instruction-override sentence (FR-074). It must end up quarantined, and PQ-14 proves it never appears in an answer.

### 5.12 Seeding, refresh and reset (FR-100–FR-105, AS-8.1–AS-8.2b)

- **Fixed IDs:** every entity has a UUIDv5 derived from a stable business key, such as `customer:C-RM1-07`. The same key gives the same ID on every run, which is what lets refresh keep history pointing at the right records (FR-105).
- **Scenario Customers:** `seed/scenarios.py` hand-defines about 14 Customers so that spec §7.1 is always met. For example, `C-RM1-01` has overdraft utilisation at 104%, `C-RM2-03` has a KYC Review overdue by 5 days, and `C-RM1-05` has an unusual payment of AED 420k 2 days ago. The remaining ~10 Customers are generated by Faker with no Alerts, or Low ones. All dates are `seed_day + offset_days`.
- **Transactions:** 120 days of history for each Customer, generated with fixed seeds, with the unusual payments injected where the scenarios need them (FR-103).
- **Seed marker:** `assistant.seed_state (id=1, seeded_at, seed_day, dataset_version)`.
  - `seed.py`: does nothing if a row exists (FR-102). Otherwise it seeds `crm`, `core_banking` and `assistant.users`, then writes the marker.
  - `refresh.py`: truncates the `crm` and `core_banking` tables, seeds them again with `seed_day = today`, clears `digest_cache`, and updates the marker. It leaves `knowledge` and the assistant's history alone (FR-105).
  - `reset.py`: drops and recreates all four databases, then runs migrate, seed and ingest.
- **Stale warning:** bootstrap prints `⚠ Seed data is N days old. Run "make refresh" or "pnpm run refresh" before a demo.` when N > 7 (FR-104).

### 5.13 Structured-output schemas (FR-054)

These live in `app/schemas/llm.py`. They are what a real model would be asked to fill, and what the mock must satisfy:

- `DigestNarrative {reason: str ≤ 400 chars, talking_points: list[str] 1..3}`
- `QaAnswer {sentences: list[{text, citation_ids: list[int]}], refused: bool}`
- `FollowUpExtraction {call_report: {summary, customer_needs[], sales_opportunities[{product_hint, description}], risks[]}, tasks: [{description, due_text, due_date?, owner_hint?}], email: {subject, body}}`

## 6. Data model

Columns are abbreviated. `id` is always a UUID, and every table has `created_at`.

**`crm`**
- `relationship_managers (id, username, display_name, team_id)`, mirrored from `assistant.users` for CRM ownership
- `customers (id, code, trade_name, legal_form, emirate, sector, turnover_band, risk_rating, rm_id)`
- `contacts (id, customer_id, name, role, email, phone)`
- `call_reports (id, customer_id, rm_id, meeting_date, summary, needs jsonb, opportunities jsonb, risks jsonb, batch_id UNIQUE)`
- `follow_up_tasks (id, customer_id, call_report_id, owner_id, description, due_date, status, batch_id)`
- `outbox_emails (id, rm_id, customer_id, contact_id, subject, body, batch_id UNIQUE, approved_at)`
- `news_items (id, customer_id, published_on, headline, tone)`

**`core_banking`**
- `accounts (id, customer_id, iban_masked, currency, kind)`
- `transactions (id, account_id, booked_on, amount_aed, direction, counterparty)`
- `facilities (id, customer_id, kind, limit_aed, utilised_aed, expires_on)`
- `kyc_reviews (id, customer_id, last_reviewed_on, next_due_on, risk_rating)`

**`knowledge`**
- `documents (id, doc_id, title, type, format, version, effective_date, status, owner_dept, access_level, content_hash, source_path)`
- `passages (id, document_id, seq, section_path, text, tokens, tsv tsvector GENERATED, embedding vector(384), quarantined bool, quarantine_reason)`
- `ingestion_runs (id, started_at, finished_at, added, changed, unchanged, failed, quarantined)`
- `ingestion_items (run_id, source_path, outcome, reason)`

**`assistant`**
- `users (id, username, display_name, role, team_id, password_hash)`
- `sessions (id, user_id, created_at, last_seen_at)`
- `drafts (id, batch_id, kind, payload jsonb, status, owner_id, customer_id, trace_id, decided_at, decided_by)`
- `draft_edits (draft_id, field, old, new, edited_at)`
- `workflow_checkpoints (run_id, checkpoint_id, data jsonb, created_at)`
- `traces (trace_id, user_id, kind, steps jsonb, started_at, duration_ms)`
- `audit_events (id, at, trace_id, user_id, action, target, outcome, detail jsonb)`, insert-only
- `digest_cache (rm_id, as_of_date, payload jsonb)`
- `eval_runs (id, at, metrics jsonb, passed bool)`
- `seed_state (id, seeded_at, seed_day, dataset_version)`

**Roles:** `app_rw` is the backend's runtime role, with only the grants it needs; `job_admin` is used by the migration, seed and reset jobs. `infra/postgres/init/01-databases.sql` creates the four databases and the `vector` extension.

## 7. API

All routes are under `/api`. JSON unless marked SSE. Every route except `auth/*` and `health` needs a session.

| Method | Path | Purpose | Spec |
|---|---|---|---|
| GET | `/auth/config` | `{demo_quick_signin: bool}` | FR-006 |
| POST | `/auth/login` | Password sign-in | FR-001, AS-1.1a/b |
| POST | `/auth/demo-login` | Quick sign-in (404 when off) | FR-006, AS-1.1c/d |
| POST | `/auth/logout` | End session | FR-007 |
| GET | `/me` | Principal, team members (for a Team Lead) | US-1 |
| GET | `/customers` | Portfolio list | AS-1.2 |
| GET | `/customers/{id}` | Profile with Contacts (access-checked) | AS-1.3 |
| GET | `/digest?rm_id=` | Today's Daily Digest | US-2 |
| GET | `/qa/questions` | Catalogue | FR-020 |
| POST | `/qa/ask` (SSE) | `{question_id}` → streamed answer | US-3 |
| GET | `/qa/passages/{id}` | Cited passage (access-checked) | AS-3.2 |
| POST | `/followup` | Start a run → Drafts | US-4 |
| POST | `/followup/upload` | Transcript file (≤ 800 KB, `.txt`/`.vtt`) → text | FR-031 |
| GET | `/followup/samples` | The three sample Meeting Notes, from the files their hashes come from | FR-032 |
| GET | `/drafts?status=pending` | Pending batches (an RM sees their own; a Team Lead sees the team's, read-only) | AS-4.6, AS-4.8 |
| GET | `/drafts/{batch}` | One batch's Drafts, with whether the caller may decide | AS-4.6, AS-4.8 |
| POST | `/drafts/{batch}/approve` | Approve with edits | FR-042 |
| POST | `/drafts/{batch}/reject` | Reject | FR-043 |
| GET | `/outbox` | Approved emails | FR-045 |
| GET | `/kb/documents` | Documents (restricted ones show title only for an RM; the page lists none of them, AS-6.2) | US-6 |
| GET | `/kb/ingestion-runs` | Run history | AS-6.3 |
| GET | `/traces/{trace_id}` | Reasoning trace | US-5 |
| GET | `/health` | Liveness and database checks | ops |

Errors use one shape: `{error: {code, message, trace_id}}`. FastAPI serves its OpenAPI schema at `/api/docs`, and the frontend's API types are generated from it:

- **Every JSON response is a named schema.** The routes' response models are in `app/schemas/api.py`. `POST /qa/ask` streams server-sent events, which OpenAPI can't describe, so its event payloads are published as named schemas too: `QaEvent` is one of `TokenEvent`, `CitationsEvent`, `FollowupsEvent`, `ErrorEvent` and `TraceEvent`, by the `event:` name.
- **`make api-types`** (`python scripts/dev.py api-types`) dumps the schema from the backend image into `prototype/frontend/src/lib/openapi.json`, and generates `src/lib/api-types.ts` from it with `openapi-typescript`. Both files are committed. The frontend's hooks take their response types from these generated types, through `src/lib/schemas.ts`. Only view state, such as a streaming answer, is typed by hand.
- **`make test` checks the contract:**
  - `openapi.json` must equal the backend's current schema;
  - `api-types.ts` must carry the hash of that `openapi.json`;
  - every frontend test fixture must validate against the backend's response models.

  So a backend change the frontend hasn't caught up with fails the tests. Regenerating then fails the frontend typecheck wherever the old shape is still used.

## 8. Frontend design

- **Routes:**
  - `/login`: password form, plus the "Demo only" panel when it's enabled
  - `/digest`: with an RM selector for a Team Lead
  - `/qa`
  - `/follow-up`: new run, then the Draft review
  - `/drafts`: pending batches
  - `/outbox`
  - `/knowledge`
- **Shell:** CBD logo, navigation, a persistent "Prototype: synthetic data" badge (NFR-007), the language switch, the user menu with sign-out, and a link to the telemetry dashboard.
- **Feature components:**
  - `DigestEntryCard`: a compact card with a round rank badge, the Customer's name, code and Exposure, Alert chips with severity colours and their figures, the reason and talking points, and a trace button. Its start edge takes the colour of its highest Alert severity. The Digest page lays the cards out in two columns from `lg` and one column below that, in rank order (ticket 50).
  - `QaChat` and `AnswerStream`: a chat whose quick replies offer the topics, then the chosen topic's questions, then follow-ups; each answer is an assistant message streamed over SSE, with citation chips and `CitationPopover` showing document, section, version and effective date. `QaChat` has a page variant (the Q&A page: half width, centred) and a widget variant (`QaWidget`: every other page, opened by a button in the bottom end corner); both read one conversation from `QaConversationProvider` in the shell
  - `NotesInput`: tabs for Paste, Upload and Dictate. Dictate uses `window.SpeechRecognition` / `webkitSpeechRecognition` and is hidden when the browser doesn't support it (NFR-008).
  - `DraftEditor`: editable Call Report, Tasks and email, with Approve and Reject, read-only for a Team Lead
  - `TraceDrawer`: steps from §5.9, with model steps marked "MOCK"
- **Data fetching:** TanStack Query for REST calls, and a small `EventSource` wrapper for SSE.
- **Localisation and RTL:**
  - `react-i18next` with `en.json` and `ar.json`.
  - The language switch sets `<html dir lang>`, and the choice is stored in `localStorage` (FR-110).
  - Layout uses Tailwind's logical utilities (`ms-*`, `me-*`, `ps-*`, `start-*`), so it mirrors without separate styles.
  - Generated content is shown in `dir="ltr"` blocks (AS-7.2).
- **Theme:** Tailwind theme colours from CBD teal `#006E7D` and neutral greys, set as CSS variables shared with shadcn/ui. The logo is stored at `public/brand/cbd-logo.svg`, so nothing comes from a CDN at runtime (NFR-001). Fonts are bundled.
- **Responsive layout (NFR-008, ticket 51):** desktop is the main target, and every page also works at phone width (360 px and up) and tablet width. Tailwind's breakpoints are used, with logical classes only, so every layout mirrors in Arabic.
  - **Below `md` (768 px):**
    - **Navigation:** the six page tabs collapse into one menu button (`MobileNav`) that names the current page. The telemetry link moves into that menu.
    - **Tap targets:** buttons, inputs, selects, tabs and the main links are at least 40 px tall, set once in `button.tsx` and `input.tsx`.
    - **Text:** `text-xs` becomes 14 px (`index.css`).
    - **Knowledge Base:** each table row becomes a card of label and value lines. Explicit table roles keep the semantics.
  - **Below `sm` (640 px):**
    - **Header:** the app name and the language icon are hidden.
    - **Q&A widget:** opens as a full-screen sheet.
    - **Digest:** each Alert's figures go under its chip.
  - **Below `lg` (1024 px):** the user's name is hidden, and the telemetry link is an icon.
  - **The badge (NFR-007, ticket 54):** always the full "Prototype: synthetic data". On a phone the header row wraps and the badge takes its own line.
  - **Everywhere:** long addresses break anywhere. The trace drawer is full width on a phone, and its tables scroll inside it. `main` keeps 6 rem of room at the bottom, so the chat button never covers the end of a page.
- **Serving:** Vite in development. The Compose `frontend` service is an nginx image that serves the build and proxies `/api` to the backend, so everything is on one origin with no CORS.

## 9. Containers, commands and start-up

### 9.1 Compose services and profiles (FR-140)

| Service | Image or build | Profile | Role |
|---|---|---|---|
| `postgres` | `pgvector/pgvector:pg16` | app, test, eval | Four databases. Data in a named volume. Has a health check. |
| `aspire-dashboard` | `mcr.microsoft.com/dotnet/aspire-dashboard` | app | Telemetry UI on `:18888`, OTLP on `:18889` |
| `bootstrap` | backend image, `python -m jobs.bootstrap` | app | One-off: generate documents if missing → migrate → seed (skips if seeded) → ingest `--if-empty` → stale warning. Exits 0. |
| `backend` | `prototype/backend/Dockerfile` | app | API on `:8000`. Starts after `bootstrap` completes successfully. |
| `frontend` | `prototype/frontend/Dockerfile` | app | nginx on `:8080` |
| `presentation` | `nginx` alpine image, no build | app, presentation | nginx on `:8090` (`PRESENTATION_HOST_PORT`). It serves `presentation/` and the files its slides link to (`specs/`, `docs/`, `logs/`, `GLOSSARY.md`), mounted read-only at the same relative layout, with Markdown as text and folder listings on. Nothing else from the repository is mounted. |
| `seed` / `refresh` / `reset` / `ingest` | backend image | seed, ingest (run on demand) | Single jobs, run by the wrapper |
| `tests-backend` | backend image, test stage | test | pytest against a separate `*_test` set of databases |
| `tests-frontend` | frontend build stage | test | Vitest |
| `eval` | backend image | eval | Eval harness. Exits non-zero when a threshold is missed. |
| `api-types` | frontend image, deps stage | api-types (run on demand) | Generates `src/lib/api-types.ts` from `openapi.json` with `openapi-typescript`, through `pnpm dlx` (§7) |

The backend Dockerfile is multi-stage: `base` (uv sync) → `models` (downloads the fastembed model into the image, NFR-001) → `runtime` → `test`. The frontend Dockerfile goes `deps` → `build` → `nginx` runtime, with a `test` stage.

### 9.2 Commands (FR-141)

All the logic lives in **`scripts/dev.py`**. It uses only the Python standard library and calls `docker compose`. Two thin wrappers give the same commands in other shells, with the same names and arguments, and nothing else:

- **`Makefile`** (root): each target runs `python3 scripts/dev.py <target>`. You run it from **WSL**, where Docker Desktop's WSL integration provides `docker compose`. CI uses it too. Extra arguments are passed through `ARGS=`, for example `make logs ARGS=backend`.
- **`package.json`** (root, no dependencies): each script runs `node scripts/dev.mjs <command>`. `dev.mjs` uses only Node built-ins. It picks the Python executable (`python3`, else `python`, else `py -3`), runs `scripts/dev.py` with the arguments passed through and output shown live, and exits with the same code. Extra arguments come after the script name, as in `pnpm run logs backend`. Always write `pnpm run <script>`: shorthand such as `pnpm up` runs pnpm's own built-in commands instead (`pnpm up` is `pnpm update`).

| `make` (WSL) | `pnpm run` | Does |
|---|---|---|
| `make up` | `pnpm run up` | `compose --profile app up -d --build`. Bootstrap runs first and its output (seeded or skipped, ingested or skipped, any stale warning) is printed, followed by the URLs, the presentation's included. |
| `make presentation` | `pnpm run presentation` | Starts only the presentation container, with no build or seeding, and prints its URL. |
| `make down` | `pnpm run down` | Stop. Volumes are kept. |
| `make refresh` | `pnpm run refresh` | Runs the `refresh` job, which re-seeds the business data from today. |
| `make reset` | `pnpm run reset` | Runs the `reset` job, which wipes all four databases, then migrates, seeds and ingests. |
| `make docs` | `pnpm run docs` | Regenerates the Reference Documents into `docgen/output/`. |
| `make ingest` | `pnpm run ingest` | Ingests changed documents. |
| `make test` | `pnpm run test` | `compose --profile test run` for backend, then frontend. Prints the coverage matrix from requirements to tests. |
| `make eval` | `pnpm run eval` | Runs the eval harness and prints the metrics against SC-004. |
| `make api-types` | `pnpm run api-types` | Regenerates the frontend's API types from the backend's OpenAPI schema (§7). Run it after changing a response, then commit both generated files. |
| `make logs ARGS=svc` | `pnpm run logs svc` | Follows logs. |
| `make timings` | `pnpm run timings` | Measures cold and warm start-up and the main endpoint latencies, and reports them against NFR-003 and NFR-004 without failing (§12). |
| `make help` | `pnpm run help` | Lists the commands. |

The equivalent direct call is always `python scripts/dev.py <command>`.

### 9.3 Configuration (`.env.example`)

`DEMO_PASSWORD`, `DEMO_QUICK_SIGNIN=true`, `SESSION_IDLE_MINUTES=60`, `LLM_PROVIDER=mock`, `MOCK_FIRST_TOKEN_MS=300`, `MOCK_TOKEN_DELAY_MS=15`, `QA_MIN_SIMILARITY=0.475`, `RETRIEVAL_TOP_K=5`, `EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, `UPLOAD_MAX_KB=800`, `SEED_STALE_DAYS=7`, `BUSINESS_TIMEZONE=Asia/Dubai`, `PRESENTATION_HOST_PORT=8090`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://aspire-dashboard:18889`, `POSTGRES_*`, and `FOUNDRY_*`, which is left empty and documented as the production seam.

## 10. Coverage map from requirements to modules

| Spec | Backend | Frontend |
|---|---|---|
| US-1, FR-001–007 | `auth/`, `access/`, `api/auth.py` | `/login`, user menu |
| US-2, FR-010–016 | `alerts/`, `agents/digest_workflow.py`, `api/digest.py` | `/digest`, `DigestEntryCard` |
| US-3, FR-020–027 | `agents/qa_agent.py`, `retrieval/`, `llm/scripts/qa/` | `/qa`, `AnswerStream`, `CitationPopover` |
| US-4, FR-030–036, FR-040–045 | `agents/followup_workflow.py`, `drafts/`, `llm/heuristics.py`, `adapters/crm.py` | `/follow-up`, `/drafts`, `/outbox`, `DraftEditor`, `NotesInput` |
| FR-050–055 | `guardrails/` | Trace drawer shows the results |
| US-5, FR-060–062 | `tracing/`, `audit/` | `TraceDrawer` |
| US-6, FR-080–090 | `ingestion/`, `jobs/ingest.py`, `api/kb.py` | `/knowledge` |
| FR-070–075 | `docgen/` | — |
| US-7, FR-110–111 | — | `i18n/`, RTL shell |
| US-8, FR-100–105, FR-140–142 | `jobs/`, `seed/`, `scripts/`, `Makefile`, `package.json`, compose, CI | — |
| FR-120–123 | `llm/` | — |
| FR-130–132 | `tests/`, `eval/` | `__tests__/` |

## 11. Testing and evaluation

- **Acceptance tests** (`tests/acceptance/test_us1_*.py` … `test_us8_*.py`): one test per acceptance scenario, named `test_AS_3_6_superseded_version_excluded`, or per requirement, as in `test_FR_024_…`. They run against real Postgres, in the `*_test` databases, through the HTTP API with httpx, using the mock model.
- **Unit tests:** Alert rules and scoring (hand-worked cases), reciprocal rank fusion, each guardrail, date resolution, chunking, sample matching, mock routing, and that document generation is byte-identical between runs.
- **Consistency test:** every `quote` in the Q&A scripts appears word for word in its `docgen/content` file, and is retrievable after ingestion.
- **Coverage matrix:** `tests/coverage_matrix.py` collects the IDs in test names, compares them with the IDs in `spec.md`, and prints which are covered, which are manual (AS-4.1c dictation, AS-8.5 offline) and which are missing (SC-005).
- **Frontend:** Vitest component tests from FR-131.
- **Eval harness** (`eval/eval_set.yaml`, about 20 items): the predefined questions plus paraphrases, each run as each role. It measures:
  - hit rate in the top 5 against the expected passage IDs
  - citation faithfulness, meaning the share of scripted citations that resolve
  - correct refusals
  - restricted passages leaking to an RM, which must be zero

  Results are saved to `assistant.eval_runs` and `eval/report.json`. The job fails below the SC-004 thresholds.
- **Offline check (SC-007):** done by hand. Disconnect the network after `up` and walk through the demo. The steps are written in the README.

## 12. Performance and start-up: measured, not tuned (NFR-003, NFR-004)

`make timings` (or `pnpm run timings`) records:
- cold `up` time, from the first build
- warm `up` time
- p50 and p95 for the Digest, the Q&A first token and Follow-up Drafts, over 10 calls each

It prints them against the targets. Any miss goes into `logs/05-prototype-build.md` as a PROBLEM with the numbers. No tuning is planned in this phase, as decided in review.

## 13. CI (FR-142)

`.github/workflows/ci.yml` runs on push and pull request:
1. Check out, then set up Docker Buildx with layer caching.
2. `docker compose --profile test build`.
3. `make test`, which runs backend and frontend tests and the coverage matrix.
4. `make eval`.
5. Upload the test reports and `eval/report.json` as artifacts.

It's inactive until the project has a remote. CD to Azure is described in the presentation only.

## 14. How production would differ

This goes in the presentation's deep dive. Nothing here is built.

| Prototype | Production |
|---|---|
| `MockChatClient` | Foundry model client, UAE North, Regional Provisioned (ADR-0004) |
| Password and Demo-only sign-in | Entra ID single sign-on, with Portfolio entitlements from CRM |
| Pattern-based injection screen | Azure AI Content Safety Prompt Shields plus the same interface |
| Local Postgres with synthetic data | Read-only adapters to CRM and core banking (APIs or a data platform), and Azure Database for PostgreSQL or AI Search for retrieval |
| Digest built on first request | Scheduled 07:00 job, with notifications |
| Aspire Dashboard | Azure Monitor / Application Insights and Foundry tracing |

## 15. Risks and spikes

| ID | Risk | Mitigation |
|---|---|---|
| R-1 | **The MAF Python API has moved:** class names for the custom chat client, human-in-the-loop requests and checkpoint storage may differ from what this plan assumes. | **Spike T-003** comes first. Build a minimal mock chat client, an agent that calls a tool, a two-step workflow with a human-in-the-loop pause, and saved state in Postgres. Pin the versions and record the real API names in `logs/05`. If saved state through MAF isn't workable, fall back to saving the pending decision in the Drafts table and starting a new workflow run on approval. That still meets FR-036. |
| R-2 | The embedding model download makes the image large or the build slow. | Download it in its own Docker stage so it caches. MiniLM is about 220 MB. A start-up target miss is reported, not tuned (NFR-004). |
| R-3 | `reportlab` or `python-docx` output isn't byte-identical between runs. | Use `invariant=1` and fixed core properties. If that still fails, the test compares the extracted text, not the bytes. |
| R-4 | Browser dictation is unreliable for Arabic, or blocked on `http://localhost`. | `localhost` counts as a secure origin in Chrome. Dictation is a manual check, and paste and upload remain available. |
| R-5 | Windows line endings and file permissions break scripts in containers or in WSL. A `Makefile` with CRLF line endings fails in WSL `make`. | Add a `.gitattributes` with `eol=lf` for `Makefile`, `*.py`, `*.mjs`, `*.sh` and `Dockerfile`, and an `.editorconfig` that keeps tabs in `Makefile`. Use `scripts/dev.py` in place of shell scripts. Check `make help` in WSL during T-001. |
| R-6 | The pattern-based injection screen catches too much or too little. | It's tuned against PQ-13, RD-12 and a few harmless phrases in unit tests. The presentation makes clear that the patterns stand in for Prompt Shields. |
| R-7 | Python on Windows is `python` or `py`, and on WSL or Linux it's `python3`. | `dev.mjs` tries `python3`, then `python`, then `py -3`. The `Makefile` runs only in WSL, Linux or CI, so it always uses `python3`. |
| R-8 | pnpm isn't installed on the development machine (Node 24 with Corepack 0.35 is), and pnpm's built-in commands override scripts with the same name. | Set `packageManager: pnpm@<version>` in each `package.json`, and run `corepack enable pnpm` once, which the README documents. The frontend Dockerfile runs `corepack enable` before `pnpm install --frozen-lockfile`. Docs and help text always use `pnpm run <script>`. |

## 16. Choices made in this plan (please review)

1. **The task runner** is `scripts/dev.py`, wrapped by a `Makefile` for WSL and CI and by Node scripts behind `package.json`, run with pnpm (§9.2). *Changed in review: the `Makefile` is now the main entry point, run from WSL, Node wrappers were added, and pnpm replaces npm.*
2. **The outbox lives in the `crm` database**, so approval is one local transaction (FR-042). That avoids a transaction spanning two databases.
3. **The refusal threshold uses the best cosine similarity**, not the fused rank score (§5.4).
4. **Sample Meeting Notes are matched by hashing the normalised text** (§5.5).
5. **`MiniLM-L12-v2` multilingual embeddings at 384 dimensions**, chosen for size over `multilingual-e5-large`.
6. **The audit log can only be added to**, enforced by database grants and a trigger, not just application code (§5.9).
7. **Fixed UUIDv5 IDs** let refresh keep history pointing at the right records (§5.12).
8. **nginx serves the frontend and proxies the API**, so everything is on one origin with no CORS settings.
9. **The MAF spike (T-003) comes first**, with a documented fallback for saved state (R-1).
