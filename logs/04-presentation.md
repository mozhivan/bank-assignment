# Phase 04: Presentation

**Goal:** build `presentation/index.html`, one local HTML file covering brief §1–§4, for a time-limited online discussion with a tech manager (tasks P-01 to P-06).
**Outputs:** [`presentation/index.html`](../presentation/index.html)
**Status:** Done 2026-12-09. Reviewed by the user. Screenshots (P-09) are added in Phase 06.

**Summary:** Sidebar plus tabs, CBD branding, Tailwind, Mermaid and Chart.js from CDNs. Sections 1–3 explain the concepts; section 4 goes deep.

---

### 2026-12-09 · CHOICE · Chart colours derived from the CBD teal and validated
**By:** Claude · **Refs:** P-01

CBD's primary teal `#006E7D` reads as grey in a chart (its chroma is below the validator's floor), so the chart series use a brighter teal `#00899B`, then orange `#E0782A` and violet `#6A4CE2`. The set passes the colour-blindness, lightness and contrast checks for all pairs. The page chrome keeps the real brand teal.

### 2026-12-09 · PROBLEM · Mermaid architecture diagram was unreadable
**By:** Claude · **Refs:** P-03, tab 2.1

The first high-level architecture, drawn in Mermaid, had about 20 crossing edges and tiny text when checked in headless Chrome. It was replaced with a layered HTML diagram: channels, assistant service with Foundry beside it, stores, systems of record, and a cross-cutting column. Mermaid stays for the flows and sequences, where its layout works. Wide left-to-right flows were also moved to full-width cards, because in half-width cards they shrank to unreadable.

### 2026-12-09 · CHOICE · Synthetic example facts that the prototype must match
**By:** Claude · **Refs:** tabs 1.2, 1.3, 1.4; tasks T-010, T-020

The examples state synthetic facts. T-020 and T-010 should reuse them so the demo matches the presentation:
- RD-02 (SME Overdraft Policy v2) §3.2: unsecured overdraft limit AED 500,000, with at least 12 months of account conduct. RD-01 (v1, Superseded) said AED 300,000.
- Digest Customers: Falaj Freight LLC (overdraft 108% of AED 1.2m, KYC Review in 12 days), Qasr Catering Est. (KYC overdue, positive news), Noor Al Sahra Trading LLC (AED 3.5m working capital line expiring in 5 days). Priority Scores 8.7, 6.3 and 6.0 follow the spec §6.2 formula.
- MN-2 sample notes: the logistics owner "Rashid", Jebel Ali warehouse.

### 2026-12-09 · CHOICE · Draft figures for the user to review
**By:** Claude · **Refs:** tabs 1.1, 1.5, 3.1, 3.2, 3.3, 4.4

Everything marked "assumption" or "draft for review" in the file is Claude's proposal, not sourced:
- the RM time split (only the 25–30% client dialogue is sourced);
- the benefit model defaults: 80 RMs, 60% adoption, 3 look-ups × 8 min, 15 min a day on the Digest, 6 meetings × 30 min;
- the roadmap: 6-week discovery, 12-week pilot with 20 RMs in 2 teams, scale from week 19;
- the gates, risks with likelihood and owners, KPI targets and eval-gate thresholds.

### 2026-12-09 · CHOICE · Illustrative MAF code, labelled as such
**By:** Claude · **Refs:** tabs 4.1, 4.3; plan R-1

Code snippets use plausible Microsoft Agent Framework names (`ChatAgent`, `AzureAIAgentClient`). They are labelled "illustrative; MAF names confirmed in spike T-003". After T-003, update the snippets to the real API.

### 2026-12-09 · MILESTONE · Sections 1–4 and the overview drafted (P-01 to P-05)
**By:** Claude · **Refs:** [`presentation/index.html`](../presentation/index.html)

Overview plus 21 tabs over four sections, with sidebar and tab navigation, URL hash routing, ←/→ keys, prev/next buttons and print styling. Three Chart.js charts (RM time, benefits with 7 sliders, roadmap) and 9 Mermaid diagrams. Every tab was checked in headless Chrome at 1440 px wide.

### 2026-12-09 · OPEN · Presentation waiting for the user's review (P-06)
**By:** Claude

### 2026-12-09 · MILESTONE · Presentation reviewed, Phase 04 closed
**By:** User · **Refs:** P-06

The user reviewed the presentation and asked for it to be committed and pushed, with no changes requested. The draft figures stay marked "draft for review" in the file. Screenshots (P-09) follow once the prototype is built.
