# 51: Mobile layout for every page of the prototype

**Task:** change request (user, 2026-12-10) · **Track:** change · **Source:** [`specs/spec.md`](../../../specs/spec.md) NFR-008, NFR-009, FR-110; [`specs/plan.md`](../../../specs/plan.md) §8

**Delivers:** NFR-008 amended (phone and tablet widths); NFR-009 and FR-110 kept; plan §8 as amended

**Blocked by:** 50

**Status:** done

## Why

- The prototype was laid out for a laptop.
- The user wants every page usable on a phone. RMs read the Digest and record meetings away from their desk.

## What to build

First amend the spec: NFR-008 adds that every page is usable at phone width (360 px and up) and tablet width in current Chrome, including Chrome's mobile device view. Desktop stays the main target.

Then, for every page in English and Arabic, at 360, 390 and 768 px wide:

- **Header and navigation:**
  - Below `md`, the six-page nav collapses into a menu button that opens a list of the pages. The current page is marked, the list works by keyboard, and Escape closes it.
  - The logo, the synthetic-data badge, the language switch and the user menu fit on one row. The badge may shorten to "Prototype".
- **Sign-in page:** the form and the "Demo only" panel stack, at full width.
- **Daily Digest:** one column, building on ticket 50's cards. The RM picker goes full width.
- **Policy & Product Q&A:**
  - **Page:** the chat is full width with a height that fits the screen, and the quick replies wrap.
  - **Widget:** on a phone, the corner widget opens as a full-screen sheet with its close button at the top. The launcher button doesn't cover page content or the sheet's controls.
  - **Citations:** the citation popover fits the screen.
- **Post-Meeting Follow-up:** the form fields, Contact checkboxes, input tabs and sample buttons stack. The notes box is full width.
- **Drafts and Draft review:**
  - The list rows become stacked cards.
  - In the editor, the Call Report fields, Follow-up Task rows (title and due date) and email fields stack.
  - Approve and Reject stay reachable at the bottom of the page without horizontal scrolling.
- **Outbox:** rows become stacked cards.
- **Knowledge Base:** both tables become a card per document and per ingestion run below `md`. Wider screens keep the tables.
- **Trace drawer:** full width on a phone. Its step tables scroll inside the drawer, not the page.
- **Throughout:**
  - **No horizontal scrolling:** the page never scrolls sideways at 360 px.
  - **Text and controls:** text stays at least 14 px, buttons and links in the main flows are at least 40 px tall, and focus stays visible.
  - **Arabic:** use logical classes only, so every layout above mirrors.
- **Plan:** §8 gets a short "Responsive layout" note with the breakpoints used.

## Acceptance criteria

- [x] NFR-008 is amended in the spec and plan §8 matches what was built.
- [x] In Chrome's device view at 360, 390 and 768 px, every page above works in English and Arabic with no horizontal page scrolling: sign-in, Digest, Q&A page and widget, Follow-up, Drafts, Draft review, Outbox, Knowledge Base and the trace drawer. The log records each width and page checked, with any problem fixed.
- [x] The main flows work end to end at 390 px: sign in, read the Digest, ask a Q&A question and open a citation, record a Follow-up, approve the Drafts, and see the Outbox.
- [x] The collapsed nav menu has tests for keyboard use and marking the current page. All existing frontend tests pass, and `make test` and CI are green.
- [x] The log has CHOICE entries for the breakpoints and the nav pattern, and a MILESTONE entry.

## Human checks

Non-blocking: the user tries the app on a real phone or in Chrome's device view and reports anything that looks wrong. Agents log this as OPEN and carry on.

## Comments

**2026-12-10, Claude:**
- **How it was checked:** in iframes of phone width in desktop Chrome, because a desktop window can't narrow to 360 px. The log's PROBLEM entry explains the method.
- **Test data:** the 390 px walk-through approved one test batch for Gulf Pearl, so there's one email in Aisha's Outbox. `make refresh` doesn't clear it, and `make reset` does.
- **Open:** the user's check on a real phone is logged as OPEN and doesn't block anything.
