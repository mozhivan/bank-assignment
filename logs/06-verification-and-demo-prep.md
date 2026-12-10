# Phase 06: Verification & demo prep

**Goal:** check the finished build again, write down the manual test cases with their results, take the presentation's screenshots and add them to it, and tidy the repository for hand-over (tickets 39, 52, 53, and any bug ticket the check opens).
**Outputs:** [`docs/testing/manual-test-cases.md`](../docs/testing/manual-test-cases.md), [`scripts/browser_check.py`](../scripts/browser_check.py), `presentation/assets/*.png`
**Status:** Done 2026-12-10. Tickets 39, 54, 52 and 53 done. Three checks are left for the user (OPEN below), and none of them blocks anything.

**Summary:** One script runs the browser cases and takes the screenshots, so the screenshots come from the run the test case file records.

---

### 2026-12-10 · CHOICE · The browser cases and the screenshots run from one Playwright script, against a fresh stack
**By:** Claude · **Refs:** ticket 39, P-09

- **Why not the desktop Chrome window:** it can't be set to an exact 1440×900 viewport at device scale 1, or to 390×844 at scale 2, and its captures include the browser's toolbar. Ticket 39 asks for both.
- **What runs it:** `scripts/browser_check.py`, in the Playwright image already on this machine (`mcr.microsoft.com/playwright/python:v1.65.3-noble`), on the Compose network. The image has the browsers but not the Python package, so the run installs `playwright==1.65.3` from PyPI inside the throwaway container. Nothing is added to the app's dependencies or Compose services.
- **What it covers:** 30 of the 36 cases, recording Pass or Fail with a note per case, and the eight required screenshots plus three optional ones (sign-in, Outbox, Knowledge Base).
- **Checked from the shell:** start-up (MT-01 to MT-03), the presentation container's responses (MT-04 to MT-06), and the audit row for the Digest trace (MT-29).
- **Which stack:** a fresh clone on empty volumes, under its own Compose project (`rm-fresh`), reset just before the recorded run. The user's own data was untouched: the cases approve and reject test Drafts.
- **One exception:** `05-draft-review.png` is a whole-page capture at 1440 px wide, because the Call Report, the Tasks, the email and Approve and Reject don't fit in 900 px.

### 2026-12-10 · PROBLEM · Four script mistakes, found before the recorded run
**By:** Claude · **Refs:** ticket 39

All four were in the script, not the app:
- **Layla's name:** the seeded Team Lead is Layla Rahman, not Layla Nasser as in the frontend test fixtures.
- **The widget case:** it reloaded the page to move to the Outbox, and a reload starts a new conversation by design (ticket 47). It now uses the app's navigation.
- **"More about Overdrafts":** after PQ-01 it isn't offered, because both other overdraft questions are already its follow-ups. The case now checks "More about KYC" after PQ-05.
- **A bare assertion:** a bare `assert` crashed the error handler, which split an empty message, and that ended the run. The citation check also counted the quote's `<mark>` before the passage had loaded. The handler is now safe, and the check waits.

### 2026-12-10 · PROBLEM · MT-36: the synthetic-data badge reads only "Prototype" below 1024 px
**By:** Claude · **Refs:** ticket 39, NFR-007, ticket 51, bug ticket [54](../.scratch/sme-rm-assistant/issues/54-bug-synthetic-badge-shortened.md)

- **The requirement:** NFR-007 asks for a persistent "Prototype: synthetic data" badge.
- **What the check found:** ticket 51 shortened the badge to "Prototype" below `lg` so the phone header fits, so nothing on a phone or tablet says the data is synthetic. The badge reads "Prototype" at 360, 390 and 768 px.
- **Why ticket 51 missed it:** its review checked the layout, not this requirement.
- **What happens next:** ticket 39 doesn't fix it. Bug ticket 54 does, and ticket 52 now waits on 54, because the required `08-mobile.png` shows the short badge.

### 2026-12-10 · CHOICE · Bug ticket 54 runs in this run, before ticket 52
**By:** Claude · **Refs:** tickets 39, 52, 54

The user asked for tickets 39 to 53. Ticket 52 waits on any bug ticket that ticket 39 opens, so without 54 neither 52 nor 53 could run. 54 is small and UI only, so it goes next, then 52 and 53.

### 2026-12-10 · MILESTONE · Ticket 39 done: 36 manual test cases, 35 pass, and the screenshots taken
**By:** Claude · **Refs:** ticket 39, P-09, SC-001 to SC-003, SC-006, AS-4.1c, AS-8.5

- **The file:** `docs/testing/manual-test-cases.md`, with the run header and one table per area.
  - Claude ran MT-01 to MT-36: 35 Pass, and MT-36 fails (bug ticket 54).
  - MT-37 to MT-39 are for the user.
- **Re-checked:**
  - SC-001: the start-up from empty volumes and the second `up`.
  - SC-002 and SC-003: the Digest and all the Q&A behaviours in the demo script.
  - SC-006: nothing reaches the CRM or the Outbox before Approve, and Reject writes nothing.
- **Screenshots:** in `presentation/assets/`, eight required (01 to 08) and three optional (09 to 11), each under 200 KB. `08-mobile.png` is retaken once ticket 54 is fixed.
- **Links:** the README's "Manual checks" and the coverage matrix's manual notes now point to the file.

### 2026-12-10 · OPEN · Three manual test cases for the user
**By:** Claude · **Refs:** ticket 39, MT-37 to MT-39

These need a person, and none of them blocks anything. Fill in the Result and Evidence columns in `docs/testing/manual-test-cases.md`:
- **MT-37:** dictation in Chrome (AS-4.1c). It passed in ticket 38.
- **MT-38:** the offline demo (SC-007, AS-8.5). It passed in ticket 38.
- **MT-39:** the app on a real phone (ticket 51).

### 2026-12-10 · MILESTONE · Ticket 54 done: the badge reads "Prototype: synthetic data" at every width
**By:** Claude · **Refs:** ticket 54, NFR-007, NFR-008, MT-32, MT-36

- **The fix:** the short "Prototype" label is gone from the badge and from both language files.
- **Below `md`:** the header row wraps, and the one badge takes its own line under the logo and the buttons. There's still a single badge, so a screen reader hears it once.
- **From `md`:** the full badge fits in the header, because ticket 51 already hid the user's name and the telemetry text below `lg`.
- **Checks:**
  - A new component test shows the full text in English and Arabic. 75 frontend tests pass.
  - MT-32 and MT-36 pass again: no sideways scrolling at 360, 390 or 768 px, and the full badge at 360, 390, 768, 1024 and 1440 px. I ran them on the user's own stack with the read-only `widths` part.
  - `08-mobile.png` is retaken, and plan §8 and the test case file are updated.

### 2026-12-10 · PROBLEM · The first `06-telemetry.png` showed a menu instead of the trace
**By:** Claude · **Refs:** ticket 52, ticket 39

- **What happened:** to make room, the script tried to close the dashboard's "Endpoint is unsecured" notice. The click hit a row's actions button instead, which scrolled the span list to the bottom and opened a menu. I only saw it in the gallery.
- **Fix:** the notice now stays. It's true for the local demo, which runs the dashboard without a sign-in token. The screenshot was retaken on the user's stack with a new read-only `telemetry_screenshot` part. It shows trace `3c6149d6…` from the top of its span list, and the audit log has a `digest_viewed` row for the same ID.

### 2026-12-10 · MILESTONE · Ticket 52 done: the screenshots are in the presentation
**By:** Claude · **Refs:** ticket 52, P-09

- **The gallery:** tab 3.4 "Prototype & Spec" has a full-width card in place of the placeholder, with all 11 screenshots in file order. Each is a figure with a caption naming its user story, `alt` text describing the screen, a relative path, `loading="lazy"`, and a plain link to the full-size image.
  - Desktop shots are cropped to 16:10 from the top. The phone shot is shown whole, at phone proportions.
- **Links:** to `docs/testing/manual-test-cases.md`, under the gallery and in the spec links.
- **"How it was built" (tab 3.5):** phase 05 Done and phase 06 In progress, both linked to their logs, matching `logs/README.md`. Phase 05 is closed in its log header too.
- **Checked:**
  - From disk (`file://`) and from the container at `:8090`, all 11 images load and every link opens. The full-size phone image is 780×1688.
  - The print PDF from headless Chromium, the same print engine as Chrome's print preview, keeps every figure whole: two per row over three pages.
- **Phase 06 stays open:** ticket 53 is still open in it.

### 2026-12-10 · OPEN · The user to look through the gallery
**By:** Claude · **Refs:** ticket 52

A check for the user that doesn't block anything: do the choice and the order of the 11 screenshots in tab 3.4 work for the presentation?

### 2026-12-10 · CHOICE · Removed four unused development items; each can still be read at `ecf93cf`
**By:** Claude · **Refs:** ticket 53, the user's DECISION in `logs/05-prototype-build.md`

`ecf93cf` is the last commit that has them:

| Removed | Why | Read it with |
|---|---|---|
| `.scratch/initial-history/` (`commit-plan.md`) | The plan for the first 19 commits; `git log` is now the record | `git show ecf93cf:.scratch/initial-history/commit-plan.md` |
| `.claude/skills/retro/` | Never run: no log entry, ticket or commit mentions it | `git show ecf93cf:.claude/skills/retro/SKILL.md` |
| `.claude/skills/to-spec/` | Never run: the spec was drafted in the Spec Kit style (phase 02 log) | `git show ecf93cf:.claude/skills/to-spec/SKILL.md` |
| `code-review` in `skills-lock.json` | No folder; the repo's skills call `review-mp` instead | `git show ecf93cf:skills-lock.json` |

- **The lock file:** `skills-lock.json` lists exactly the nine upstream skills that have a folder. `review-mp` is the repo's own skill, so it has no entry.
- **Dangling references fixed:**
  - `implement-spec` refers to `specs/spec.md` in place of `/to-spec`, and its hand-over no longer updates the commit plan. Its `agents/openai.yaml` matches.
  - The `setup-matt-pocock-skills` explainer no longer names `to-spec`.
- **References left in place:**
  - Old entries in `logs/`, because they're history.
  - Ticket 53 and `runs.md`, because they're the work record of this cleanup, which the user chose to keep.

### 2026-12-10 · MILESTONE · Ticket 53 done, and phase 06 closed
**By:** Claude · **Refs:** tickets 39, 52, 53, 54

- **Done:**
  - The final check (ticket 39): 36 manual test cases, all passing after bug ticket 54.
  - The screenshots in the presentation (52).
  - The repository tidied for hand-over (53).
- **Statuses:** phase 06 is Done in `logs/README.md` and in the presentation's "How it was built" table.
- **Still for the user, none of it blocking:** MT-37 to MT-39 (dictation, the offline demo, a real phone), and a look at the gallery's choice and order.

### 2026-12-10 · MILESTONE · Run 39–54 reviewed: three small fixes
**By:** Claude · **Refs:** tickets 39, 52, 53, 54

I reviewed `d4d4c95..d86d816` on the two axes.

**Standards**
- **The phase 05 header:** my "Done" status had replaced the line's run-by-run history instead of adding to it. The history is back, after "Done 2026-12-10".
- **`scripts/browser_check.py`:** the API sign-in was written out twice. It's now one helper.
- **Judgement call, left as is:** choosing a Customer by name is repeated twice. It's two lines, and its paths write Drafts, so they can't be rerun safely on the user's stack.

**Spec**
- **The test case file:** its rerun row didn't name the commit it used. It now names `9ba557f`.
- **Every criterion in tickets 39, 52, 53 and 54** was seen to pass. The documented exceptions stand: the whole-page `05` screenshot, the retaken `06` and `08`, and the work-record references in ticket 53.

