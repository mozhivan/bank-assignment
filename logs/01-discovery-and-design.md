# Phase 01: Discovery & design review

**Goal:** turn the assignment brief into a shared understanding through a structured design review: eight rounds of numbered questions, each with a recommended answer.
**Outputs:** [`GLOSSARY.md`](../GLOSSARY.md), [ADR-0001 to ADR-0004](../docs/adr/), [`docs/research/uae-context.md`](../docs/research/uae-context.md)
**Status:** Done (2026-12-08)

**Summary:** There are two deliverables: an HTML presentation for a tech manager, and a separate working prototype with a mocked LLM for Commercial Bank of Dubai. The prototype has three use cases (Policy & Product Q&A, Daily Digest, Post-Meeting Follow-up), is built on Microsoft Foundry and Microsoft Agent Framework, and is designed for CBUAE's data-residency rules. Specs come first.

---

### 2026-12-08 · DECISION · Audience and presentation format
**By:** User

The audience is a tech manager in a time-limited discussion. Sections 1–3 stay at concept level, and only the Technical Deep Dive goes deep. The presentation is a single local HTML file (Tailwind, Mermaid and Chart.js from CDNs) with sidebar and tab navigation, not slides.

### 2026-12-08 · DECISION · Setting: Commercial Bank of Dubai, with CBD branding
**By:** User

The proposal is set at CBD, regulated by CBUAE, and uses CBD's name, logo and brand colours. Claude added a requirement that all data and documents are visibly labelled synthetic (spec NFR-007), so the material can't be mistaken for real CBD content.

### 2026-12-08 · DECISION · Two separate deliverables
**By:** User

The presentation covers the brief's sections 1–4. The prototype really works, but with mocked LLM responses, and is set up separately. The prototype gets a spec written before any code, and the presentation links to it.

### 2026-12-08 · DECISION · The three use cases
**By:** User · **Refs:** [`GLOSSARY.md`](../GLOSSARY.md)

1. Policy & Product Q&A
2. Portfolio Daily Digest / Proactive Alerts
3. Post-Meeting Notes → Call Report and Follow-ups

The user's own wording replaced Claude's first proposal, which had a "Meeting Brief" in place of the Daily Digest.

### 2026-12-08 · CHOICE · Vocabulary fixed in the glossary
**By:** Claude, approved by the user · **Refs:** [`GLOSSARY.md`](../GLOSSARY.md)

Customer means the SME business; Contact means a person who acts for it. "SME" is used over "SMB" to match the brief, and "Call Report" over "CRM entry" to match banking practice. The user's descriptions said "client", which is mapped to Customer or Contact.

### 2026-12-08 · DECISION · Rules rank the Daily Digest
**By:** User · **Refs:** [ADR-0001](../docs/adr/0001-rules-rank-the-daily-digest.md)

Deterministic rules detect and score Alerts. The LLM only writes the reason to call. This keeps the ranking auditable and means a breach can never be silently dropped.

### 2026-12-08 · DECISION · The assistant drafts, the RM sends
**By:** User · **Refs:** [ADR-0002](../docs/adr/0002-assistant-drafts-rm-sends.md)

Nothing reaches the CRM or a Customer without the RM's approval. Approved emails go to the RM's outbox. This applies to production as well as the prototype.

### 2026-12-08 · PROBLEM · ADR-0002 used a term before it was agreed
**By:** Claude · **Refs:** [ADR-0002](../docs/adr/0002-assistant-drafts-rm-sends.md)

The first draft said "Call Report" before the user had approved that term. Claude reverted it to "CRM entry", then restored "Call Report" once the term was agreed. Lesson: write ADRs only in vocabulary that is already settled.

### 2026-12-08 · DECISION · Prototype stack
**By:** User

The backend is FastAPI in Python and the frontend is React (Vite, TypeScript, Tailwind, shadcn/ui, react-i18next). Postgres with pgvector hosts four databases: `crm`, `core_banking`, `knowledge` and `assistant`. Docker Compose drives local runs and CI.

### 2026-12-08 · DECISION · Microsoft Foundry and Microsoft Agent Framework
**By:** User · **Refs:** [ADR-0003](../docs/adr/0003-microsoft-foundry-and-agent-framework.md)

The user chose this over Claude's recommendation of plain Python pipelines. The prototype runs real MAF agents and workflows with a mock chat client.

### 2026-12-08 · DECISION · Only the LLM is mocked; Q&A uses predefined questions
**By:** User

Retrieval (keyword plus vector search), guardrails, tool calls and approvals all run for real. Q&A uses predefined questions with follow-ups and scripted answers. Meeting Notes use three scripted samples, with a heuristic extractor for anything else. No real service is called at runtime.

### 2026-12-08 · RESEARCH · UAE data residency and model hosting
**By:** Claude (research agent) · **Refs:** [`docs/research/uae-context.md`](../docs/research/uae-context.md)

- **The rule:** CBUAE's Outsourcing Regulation (Art. 6.1 and 6.3) keeps confidential customer data in the UAE.
- **Azure:** UAE North processes GPT models in-region only on reserved capacity (Regional Provisioned).
- **AWS:** in the UAE region, frontier models are available only through Global routing, which can send data out of the UAE.
- **Google Cloud:** there is no UAE region.
- **Confidence:** the CBUAE AI guidance note (February 2026) and the PDPL banking carve-out come from law-firm summaries, because the official pages refused automated access (HTTP 403). Some model names on the Azure region page look unusual, so they must be rechecked before quoting.

### 2026-12-08 · RESEARCH · The "60% of RM time on admin" figure has no primary source
**By:** Claude (research agent) · **Refs:** [`docs/research/uae-context.md`](../docs/research/uae-context.md)

The widely repeated figure couldn't be traced to a primary source, so the Business Benefits tab will use an assumptions model with cited benchmarks (McKinsey, Morgan Stanley, Accenture, BCG) instead.

### 2026-12-08 · DECISION · Production models run in the UAE on reserved Foundry capacity
**By:** User · **Refs:** [ADR-0004](../docs/adr/0004-in-uae-model-hosting.md)

Production uses Foundry in UAE North on Regional Provisioned capacity. Global pay-as-you-go is rejected because it breaks Art. 6.3. On-premise open models (Jais 2, Qwen3) are the exit plan.

### 2026-12-08 · DECISION · Synthetic knowledge base and seeding
**By:** User

The project includes:
- a generator for 12 Reference Documents (PDF, DOCX and Markdown)
- a real 8-stage ingestion pipeline
- a read-only Knowledge Base page
- seeding that gives identical data every run, with dates relative to the seed day
- one Superseded policy version and one Restricted Document, to show filtering by version and by role

### 2026-12-08 · DECISION · Arabic support is UI only
**By:** User

The UI switches between English and Arabic, with right-to-left layout in Arabic. Generated text and documents stay in English. The presentation describes generating Arabic as a production capability.

### 2026-12-08 · MILESTONE · Shared understanding confirmed
**By:** User

All design-review questions are settled. The user confirmed that "no real services" applies at runtime only, and that Claude will draft the pilot size, roadmap, KPI targets and risks for review.
