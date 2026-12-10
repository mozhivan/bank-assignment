# 39: P-09 Final browser check, manual test cases and screenshots

**Task:** P-09 (first half; amended by the user 2026-12-10) · **Track:** track-p · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#p-09-prototype-screenshots), [`README.md`](../../../README.md) "Demo script" and "Manual checks"

**Delivers:** SC-001 to SC-003, SC-006 and SC-007 checked again on the finished build; AS-4.1c and AS-8.5 (the manual rows of the coverage matrix); the screenshots P-09 asks for. Adding them to the presentation is ticket 52.

**Blocked by:** 48, 49, 50, 51 (every change ticket, so the check and the screenshots show the final build)

**Status:** done

## Why

- T-066 (ticket 38) checked the build as it stood on 2026-12-10. Tickets 42 to 51 changed it after that.
- The checks were done as a checklist in ticket 38's comments. Nothing in the repo lists the manual test cases or records their results.
- The presentation needs screenshots of the final build, taken from the same run, so they match what was checked.

This ticket starts phase 06 (Verification & demo prep): create `logs/06-verification-and-demo-prep.md` and set its row to "In progress" in `logs/README.md`.

## What to build

### 1. A manual test case file

Write `docs/testing/manual-test-cases.md`. It lives under `docs/` so the presentation container (ticket 49) can serve it.

- **Run header:**
  - date
  - commit SHA
  - browser and version, and the OS
  - the window sizes used
  - the seed day (run `refresh` first, so the dates are current)
  - who ran which cases (Claude or the user)
- **One table per area.** Columns: ID (`MT-01` …), Refs (spec IDs or ticket numbers), Preconditions, Steps, Expected, Result (`Pass`, `Fail` or `Not run`), Evidence (a screenshot link or a short note).
- **Areas and cases.** Each case is a short, repeatable step list, not prose:
  - **Start-up:** a fresh `up` prints the URLs, including the presentation. A second `up` skips seeding and ingestion. The stale-data warning appears when the data is old (SC-001, FR-102, FR-104, ticket 49).
  - **Presentation container (49):** the slides at `:8090`. Links to the spec, an ADR, the ADR folder and the glossary open readable. `/prototype/`, `/.env` and `/.git/` return 404.
  - **US-1 sign-in and access:**
    - password sign-in, and a wrong password showing the generic message
    - the Demo-only panel
    - the Team Lead's RM picker
    - sign-out
    - an RM can't open another RM's Customer
  - **US-2 Daily Digest:**
    - the ranking and the first entry named in the README
    - the two-column cards (50)
    - the "no action today" line
    - the trace drawer, and the link to the telemetry dashboard
  - **US-3 Q&A:**
    - an answer with a citation on every sentence, and the citation popover
    - only the current version of the overdraft policy cited
    - follow-up questions and Change topic
    - "Not found in CBD policy"
    - the injection question blocked, with the guardrail named
    - the pricing question as an RM and as the Team Lead
    - the widget on another page (47)
  - **US-4 Follow-up:**
    - a sample note becomes Drafts
    - edit a Task, Approve, and the email in the Outbox
    - Reject writes nothing
    - a `.txt` upload
    - a Team Lead sees Drafts read-only
  - **US-5 traces:** the same trace ID in the drawer, the telemetry dashboard and the audit log.
  - **US-6 Knowledge Base:** the documents with version, status and passage count, no Restricted Documents, and the ingestion runs.
  - **US-7 Arabic:** every page right to left and translated. Generated text stays English, left to right. The choice survives a reload.
  - **Mobile (51):** every page at 360, 390 and 768 px, with no sideways scrolling. The collapsed menu works. The main flow works end to end at 390 px.
  - **API docs:** `/api/docs` loads with only local assets.
  - **Rows for a person** (marked "For the user", see Human checks): dictation in Chrome (AS-4.1c), the offline demo (SC-007, AS-8.5), and the app on a real phone (51).
- **Link the file** from the README's "Manual checks" section. The coverage matrix's `MANUAL` notes in `tests/coverage_matrix.py` point to the file in place of "T-066".

### 2. Run the cases in Chrome

- Run every case not marked for the user in Chrome, against the running app (`make up` after `refresh`), and fill in Result and Evidence.
- **A failing case:**
  - Log it as a PROBLEM in `logs/06-…`.
  - Open a bug ticket for it, from the next free number, with `Track: change`.
  - Don't fix it in this ticket.
  - If the bug shows in a required screenshot, retake that screenshot after the fix, and add the bug ticket to ticket 52's `Blocked by:`.

### 3. Screenshots

Save to `presentation/assets/`. Each file has a two-digit prefix in the order the presentation will show it:

| File | Shows | Refs |
|---|---|---|
| `01-digest.png` | Daily Digest as `rm.aisha`, two-column cards | US-2 |
| `02-digest-trace.png` | The trace drawer on the first entry: rule results, score, the MODEL (MOCK) step | US-5, FR-062 |
| `03-qa-citation.png` | A Q&A answer with its citations and the popover open on [1] | US-3, AS-3.2 |
| `04-qa-guardrail.png` | The injection question blocked, with the guardrail named | AS-3.5 |
| `05-draft-review.png` | Draft review: Call Report, Tasks with due dates, email, Approve and Reject | US-4 |
| `06-telemetry.png` | The same trace in the Aspire Dashboard | NFR-006 |
| `07-arabic.png` | A page in Arabic, right to left, with English generated text | US-7 |
| `08-mobile.png` | The Digest or Q&A at 390 px wide | NFR-008 (51) |

These are optional, if they read well: the sign-in page with the Demo-only panel, the Outbox, and the Knowledge Base.

**How to capture:**
- **Viewport only:** no browser toolbar, tabs, bookmarks, profile picture or other windows.
- **Desktop shots:** a 1440×900 viewport at device scale 1.
- **Phone shot:** 390×844 at device scale 2.
- **Data:** the badge "Prototype: synthetic data" is visible in every app screenshot. Only synthetic demo data is shown.
- **Format:** PNG, each optimised to under about 500 KB.
- **Tool:** any tool that saves files works, for example Chrome's own capture or a Playwright script. If a script is added, it stays out of the app's dependencies and Compose services, and the choice is logged as CHOICE.
- **Evidence:** the matching test cases link to the screenshots as evidence.

## Acceptance criteria

- [x] `docs/testing/manual-test-cases.md` exists with the run header and every area above. Every case has a result, or is marked "For the user".
- [x] Every failing case has a PROBLEM entry and a bug ticket, and the user has seen them.
- [x] The eight required screenshots are in `presentation/assets/`, captured as described, from the run recorded in the file.
- [x] The README's "Manual checks" and the coverage matrix's manual notes point to the file. `make test` still passes, and the coverage matrix shows 0 missing.
- [x] `logs/06-verification-and-demo-prep.md` exists, with a MILESTONE for the run and an OPEN entry for the rows left for the user. `logs/README.md` shows phase 06 as "In progress".

## Human checks

Non-blocking: the rows marked "For the user" are dictation in Chrome, the offline demo and the app on a real phone. The user fills in their results. Agents log them as OPEN, and the ticket closes. The user last passed dictation and the offline demo on 2026-12-10 (ticket 38).

## Comments

**2026-12-10, Claude:**
- **Result:** 36 cases. 35 pass, and MT-36 fails: the synthetic-data badge reads only "Prototype" below 1024 px (NFR-007).
  - The failure has a PROBLEM entry in `logs/06-…` and bug ticket 54. Ticket 52 now waits on 54, because `08-mobile.png` shows it.
  - The run's hand-over reports it to the user. 54 is built next in this run, and `08-mobile.png` is retaken after the fix.
- **How the cases ran:** in Chromium through Playwright, not the desktop Chrome window, which can't be set to the viewports this ticket asks for (CHOICE in `logs/06-…`). They ran against a fresh stack, so the user's data wasn't touched.
- **For the user:** MT-37 to MT-39, logged as OPEN.
