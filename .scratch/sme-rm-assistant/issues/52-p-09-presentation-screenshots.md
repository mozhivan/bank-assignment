# 52: P-09 Add the prototype screenshots to the presentation

**Task:** P-09 (second half; split from ticket 39 by the user 2026-12-10) · **Track:** track-p · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#p-09-prototype-screenshots), [`presentation/index.html`](../../../presentation/index.html) tab 3.4 "Prototype & Spec"

**Delivers:** P-09's "done when": the screenshots are embedded from `presentation/assets/`, stored next to the HTML file with relative paths

**Blocked by:** 39, 54 (ticket 39 opened 54 because `08-mobile.png` shows the bug)

**Status:** done

## Why

- The "Prototype & Spec" tab still has the placeholder "Screenshots are added here once the prototype is built (task P-09)."
- Ticket 39 captures the screenshots from the final browser check. This ticket puts them in the slides.

## What to build

- **Gallery:** replace the dashed placeholder in tab 3.4 with the screenshots from `presentation/assets/`, in their file-name order (`01-…` to `08-…`, then any optional ones).
  - Each is a `<figure>` with a one-line caption that names what it shows and its user story, for example "Daily Digest: Customers ranked by Alert priority (US-2)".
  - Each has `alt` text that describes the screen, not just its title.
  - Use relative paths only (`assets/01-digest.png`), and `loading="lazy"`.
  - Clicking a screenshot opens it full size: a plain link to the image is enough, with no new library.
  - The layout fits the tab's existing card and grid style. The phone screenshot sits at phone proportions, not stretched to a desktop width.
- **Link the test record:** add a link under the gallery to `../docs/testing/manual-test-cases.md`, for example "Checked by hand on <date>: manual test cases", next to the existing links to the spec, plan and ADRs.
- **Update the stale status table** in tab 3.5 "How it was built": phase 05 (Prototype build) says "Not started", and so does phase 06. Set them from `logs/README.md`, and link the phase log files the way phases 00 to 04 are linked.
- **Print:** the print/PDF styling from P-06 keeps the screenshots legible and doesn't split a figure across pages.
- **Close phase 06**, if no other ticket is open in it:
  - Add a MILESTONE entry to `logs/06-verification-and-demo-prep.md`.
  - Set phase 06 to "Done" in `logs/README.md` and in the presentation's table.
  - Set phase 05 to "Done" too, if every prototype ticket is done.

## Out of scope

- Other changes to the slides' content.
- Making the presentation work offline: it still loads its libraries from CDNs (see ticket 49).

## Acceptance criteria

- [x] The placeholder is gone. The "Prototype & Spec" tab shows every screenshot in `presentation/assets/`, each with a caption and `alt` text, embedded with relative paths.
- [x] The screenshots load when `presentation/index.html` is opened from disk and from the presentation container at `:8090` (ticket 49). Clicking one opens it full size.
- [x] The link to the manual test cases works from both. The "How it was built" table matches `logs/README.md`.
- [x] Print preview in Chrome shows the gallery legibly, with no figure split across pages.
- [x] The log has a MILESTONE entry. Phase 06 is closed if nothing else is open in it.

## Human checks

Non-blocking: the user looks through the tab and says whether the choice and order of screenshots work for the presentation. Agents log this as OPEN, and the ticket closes.

## Comments

**2026-12-10, Claude:**
- **Print preview:** checked with a PDF printed by headless Chromium, the same print engine as Chrome's print preview. The desktop Chrome window wasn't used.
- **Phase 06:** stays open, because ticket 53 is still open in it, so this ticket only closes phase 05.
- **The user's look at the gallery:** logged as OPEN.
