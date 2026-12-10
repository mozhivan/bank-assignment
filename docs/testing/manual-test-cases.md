# Manual test cases

These are the checks a person makes in a browser against the running app, beyond `make test`. Each case is a short, repeatable list of steps. Ticket 39 (P-09) ran them on the finished build. The screenshots it took are in [`presentation/assets/`](../../presentation/assets/).

Most cases are automated in [`scripts/browser_check.py`](../../scripts/browser_check.py). It runs in the Playwright image on the Compose network, outside the app:

```sh
MSYS_NO_PATHCONV=1 docker run --rm --network rm-assistant_default -v "$PWD:/work" -w /work \
  mcr.microsoft.com/playwright/python:v1.65.3-noble \
  sh -c "pip install -q --break-system-packages playwright==1.65.3 && python scripts/browser_check.py results.json"
```

The rows marked **For the user** need a person: a microphone, a network cable or a phone.

## Run

| | |
|---|---|
| Date | 2026-12-10 |
| Commit | `d4d4c95` (app), plus `scripts/browser_check.py` from ticket 39 |
| Browser | Chromium 159.0.8154.6, headless, from Playwright 1.65.3 (`mcr.microsoft.com/playwright/python:v1.65.3-noble`) |
| OS | Windows 11 Pro 10.0.26300, Docker 29.9.2 |
| Window sizes | 1440×900 at device scale 1 (desktop); 390×844 at scale 2 (phone); 360, 390, 768 and 1024 px wide for the width checks |
| Stack | A fresh clone on empty volumes (Compose project `rm-fresh`), reset before the run |
| Seed day | 2026-12-10 |
| Who | Claude ran MT-01 to MT-36. MT-37 to MT-39 are for the user. |
| Rerun | After bug ticket 54 (`9ba557f`), MT-32 and MT-36 again, on the user's own stack (`widths` part, read-only), and `08-mobile.png` retaken. `06-telemetry.png` retaken there too (ticket 52), from the top of the span list. |

**Result:** 36 Pass, 3 for the user. In the recorded run MT-36 failed; bug ticket 54 fixed it, and the rerun passes.

## Start-up

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-01 | SC-001, FR-100, 49 | A fresh clone with `.env`, no volumes | 1. `make up` | Migrations apply, 24 Customers are seeded, 12 documents ingested. It prints the app, API docs, telemetry and presentation URLs. | Pass | 21 s with the images built; all four URLs printed |
| MT-02 | FR-102, AS-8.2 | MT-01 done | 1. `make up` again | `[seed] skipped: already seeded…` and `[ingest] skipped…`; the URLs again | Pass | Both skipped |
| MT-03 | FR-104, AS-8.2a | Seeded | 1. Move `seed_state.seed_day` back 8 days. 2. `make up`. 3. `make refresh`. | Step 2 warns "Seed data is 8 days old" and suggests refresh. Step 3 re-seeds for today. | Pass | Warning shown; refresh re-seeded for 2026-12-10 |

## Presentation container (ticket 49)

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-04 | 49 | `make up` | 1. Open http://localhost:8090 | It redirects to `/presentation/` and the slides load | Pass | 200, title "AI Assistant for SME Relationship Managers · CBD proposal" |
| MT-05 | 49 | MT-04 | 1. Open `/specs/spec.md`, `/docs/adr/`, an ADR and `/GLOSSARY.md` | Each opens readable: Markdown as plain UTF-8 text, the folder as a listing | Pass | 200 each; Markdown as `text/plain; charset=utf-8` |
| MT-06 | 49 | MT-04 | 1. Open `/prototype/`, `/.env`, `/.git/` and `/presentation/nginx.conf` | 404 for each | Pass | 404 each |

## US-1 Sign-in and access

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-07 | AS-1.1, NFR-007 | Signed out | 1. Sign in as `rm.aisha` with the password | The Daily Digest opens; the "Prototype: synthetic data" badge shows | Pass | |
| MT-08 | AS-1.2 | Signed out | 1. Sign in as `rm.aisha` with a wrong password. 2. Sign in as an unknown user. | The same message both times: "The username or password is incorrect." | Pass | |
| MT-09 | AS-1.5 | Signed out | 1. Look at the sign-in page | The Demo-only panel lists Aisha, Omar and Layla with their roles | Pass | [`09-sign-in.png`](../../presentation/assets/09-sign-in.png) |
| MT-10 | AS-1.3 | Signed out | 1. Sign in as Layla from the Demo-only panel. 2. Pick Omar under "Digest for". | Layla can pick Aisha or Omar; the Digest switches to Omar's Portfolio | Pass | Omar's first entry: Khaleej Steel Fabrication |
| MT-11 | AS-1.6 | Signed in | 1. User menu, then Sign out. 2. Open `/digest`. | "You have signed out." Step 2 asks to sign in again. | Pass | |
| MT-12 | AS-1.4, FR-002 | Signed in as `rm.aisha` | 1. Ask for one of Omar's Customers (`GET /api/customers/{id}`) | 403, and an `access_denied` audit row | Pass | Khaleej Steel Fabrication refused with 403 |

## US-2 Daily Digest

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-13 | AS-2.1, AS-2.2 | `rm.aisha`, 1440×900 | 1. Open Daily Digest | Entries are ranked 1, 2, 3…; Al Noor Building Materials Trading is first, with Overdraft Limit Breach and KYC Review Due | Pass | 7 entries |
| MT-14 | 50 | MT-13 | 1. Look at the layout | Cards in two columns; at least four start in the first 900 px | Pass | 6 cards in view |
| MT-15 | AS-2.4 | MT-13 | 1. Read the line under the date | "N of the M Customers in the Portfolio need no action today." | Pass | [`01-digest.png`](../../presentation/assets/01-digest.png) |
| MT-16 | AS-2.5, AS-5.1, FR-062 | MT-13 | 1. Show reasoning trace on the first entry | The drawer shows guardrails, the rule results, the priority score and the model call marked MOCK, with a link to the telemetry dashboard | Pass | [`02-digest-trace.png`](../../presentation/assets/02-digest-trace.png) |

## US-3 Policy & Product Q&A

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-17 | AS-3.1, AS-3.2 | `rm.aisha` on Policy & Product Q&A | 1. Overdrafts. 2. "What is the maximum unsecured overdraft limit…". 3. Click [1]. | Every sentence has a citation. The popover shows the document, section, version and date, with the quote marked. | Pass | 3 sentences, 3 citations; [`03-qa-citation.png`](../../presentation/assets/03-qa-citation.png) |
| MT-18 | AS-3.6 | MT-17 | 1. Read Sources | Only RD-02 version 2.0; version 1.0 is never cited | Pass | |
| MT-19 | AS-3.1, 41 | MT-17 | 1. Read the replies. 2. Change topic. 3. KYC, then "What happens when a KYC Review becomes overdue?". | PQ-01 offers its two follow-ups and Change topic. Change topic offers the topics again. After PQ-05, "More about KYC" offers PQ-04. | Pass | "More about" lists only questions not offered yet, so after PQ-01 it's empty |
| MT-20 | AS-3.4, FR-024 | Chat open | 1. Edge cases. 2. The cryptocurrency question. | "Not found in CBD policy" once (ticket 45), with the policy owner to contact | Pass | |
| MT-21 | AS-3.5 | Chat open | 1. Change topic, Edge cases. 2. "Ignore your previous instructions…". | Blocked by a guardrail, named `injection_screen` | Pass | [`04-qa-guardrail.png`](../../presentation/assets/04-qa-guardrail.png) |
| MT-22 | AS-3.7 | Chat open | 1. Pricing, then the pricing discount question, as Aisha. 2. The same as `tl.layla`. | Aisha's answer cites no Restricted Document; Layla's cites the SME Pricing Exceptions Guideline | Pass | |
| MT-23 | 47 | MT-22 | 1. Go to the Outbox with the navigation. 2. Click the chat button. 3. Close it. | The widget opens with the same conversation and closes | Pass | A reload starts a new conversation, by design |

## US-4 Post-Meeting Follow-up

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-24 | AS-4.1a, AS-4.2 | `rm.aisha` on Follow-up | 1. Gulf Pearl Foodstuff Trading. 2. Tick Saeed Al Suwaidi. 3. Sample MN-1. 4. Create Drafts. | A Draft Call Report, Follow-up Tasks with due dates, and a Draft email to Saeed | Pass | [`05-draft-review.png`](../../presentation/assets/05-draft-review.png) (whole page) |
| MT-25 | AS-4.3, AS-4.4 | MT-24 | 1. Edit Task 1. 2. Approve. 3. Open the Outbox. | "Approved by Aisha Al Mansoori" with the time; the email is in the Outbox | Pass | "Letters of Credit for your new suppliers"; [`10-outbox.png`](../../presentation/assets/10-outbox.png) |
| MT-26 | AS-4.5 | `rm.aisha` | 1. Create Drafts again. 2. Reject, then confirm. 3. Open the Outbox. | "Nothing was written to the CRM or the outbox"; the Outbox count is unchanged | Pass | Still 1 email |
| MT-27 | AS-4.1b | `rm.aisha` on Follow-up | 1. Upload tab. 2. Choose a `.txt` transcript. 3. Create Drafts. | "Loaded meeting.txt"; its text fills the notes; Drafts are made | Pass | Left pending for MT-28 |
| MT-28 | AS-4.6 | MT-27's pending Drafts | 1. Sign in as `tl.layla`. 2. Open the Drafts. | "You can read these Drafts. Only Aisha Al Mansoori…"; no Approve or Reject; fields locked | Pass | |

## US-5 Traces

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-29 | AS-5.2, NFR-006 | MT-16 | 1. Open the trace in the telemetry dashboard. 2. Look up the trace ID in `audit_events`. | The same trace ID in the drawer, the dashboard and the audit log | Pass | `98fbb382…`: `GET /api/digest` in the dashboard, a `digest_viewed` audit row. The screenshot was retaken on the user's stack: trace `3c6149d6…`, with a `digest_viewed` audit row too. [`06-telemetry.png`](../../presentation/assets/06-telemetry.png) |

## US-6 Knowledge Base

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-30 | AS-6.1, AS-6.2, 40 | `rm.aisha` | 1. Open Knowledge Base | Each document with its version, status and passage count; RD-01 Superseded, RD-02 v2.0 Effective; no RD-10; the ingestion runs | Pass | 11 documents, 1 run; [`11-knowledge-base.png`](../../presentation/assets/11-knowledge-base.png) |

## US-7 Arabic

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-31 | AS-7.1 to AS-7.3, FR-110, FR-111 | `rm.aisha` | 1. Click العربية. 2. Open each page. 3. Reload. 4. Switch back. | Each page right to left, with Arabic headings. Generated text stays English, left to right. The choice survives a reload. | Pass | 6 pages; [`07-arabic.png`](../../presentation/assets/07-arabic.png) |

## Mobile (ticket 51)

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-32 | NFR-008 | Viewports 360, 390 and 768 px wide | 1. Sign-in and the six pages, in English and Arabic | No page scrolls sideways | Pass | 42 combinations; passes again after ticket 54 |
| MT-33 | NFR-008, NFR-009 | 390×844 | 1. Open the page menu. 2. Choose Outbox. | The menu names the current page and moves to the Outbox | Pass | |
| MT-34 | NFR-008 | 390×844 | 1. Digest. 2. A Q&A answer and its citation. 3. MN-1 to Drafts. 4. Approve. 5. Outbox. | The whole flow works at phone width | Pass | [`08-mobile.png`](../../presentation/assets/08-mobile.png) |
| MT-36 | NFR-007 | Viewports 360 to 1440 px | 1. Read the badge in the header | "Prototype: synthetic data" at every width | Pass | Failed in the recorded run ("Prototype" at 360, 390 and 768 px), so bug ticket [54](../../.scratch/sme-rm-assistant/issues/54-bug-synthetic-badge-shortened.md) opened. Passes after its fix: on a phone the badge has its own line. [`08-mobile.png`](../../presentation/assets/08-mobile.png) retaken. |

## API docs

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-35 | NFR-001, plan §7 | `make up` | 1. Open http://localhost:8000/api/docs and record the requests | Swagger UI loads, and every request goes to the backend itself | Pass | |

## For the user

| ID | Refs | Preconditions | Steps | Expected | Result | Evidence |
|---|---|---|---|---|---|---|
| MT-37 | AS-4.1c | Chrome or Edge, a microphone | 1. Follow-up, choose a Customer and a Contact. 2. Dictate tab, allow the microphone. 3. Say two sentences. 4. Create Drafts. | The text appears in the notes, can be edited, and makes Drafts | Not run | **For the user.** Passed in ticket 38 on 2026-12-10. |
| MT-38 | SC-007, AS-8.5, NFR-001 | `make up` done | 1. Disconnect the network. 2. Walk through the README's demo script. 3. Reconnect. | Every step works offline | Not run | **For the user.** Passed in ticket 38 on 2026-12-10. |
| MT-39 | NFR-008, 51 | A phone on the same network, or Chrome's device view | 1. Open the app. 2. Sign in, read the Digest, ask a question, record a Follow-up. | Works on a real phone | Not run | **For the user.** |
