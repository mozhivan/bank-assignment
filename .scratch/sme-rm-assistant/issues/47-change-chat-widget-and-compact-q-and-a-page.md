# 47: Chat widget on every page, and a compact Q&A page

**Task:** change request (user, 2026-12-10) · **Track:** change · **Source:** [`specs/spec.md`](../../../specs/spec.md) AS-3.1, FR-020 as amended

**Delivers:** AS-3.1, FR-020 (amended); AS-3.2 to AS-3.5, FR-021, FR-110 kept

**Blocked by:** 41

**Status:** done

## What to build

- A visual change only: the same catalogue, quick replies, answers, citations, refusals, blocks and traces.
- **Q&A page:** the chat is the page variant, half the page width and centred, with no info block.
- **Every other page:** a round button in the bottom corner on the reading-end side (bottom-right in English, bottom-left in Arabic) opens the chat as a compact widget docked above it. The button closes it again, and so does the widget's close button.
- The page and the widget share one conversation, which carries on across pages for the rest of the session.
- Arabic, right to left, and keyboard use: opening the widget moves focus into it, and closing it returns focus to the button.

## Acceptance criteria

- [x] On a page other than Q&A, the button opens the widget with the topics, and a question can be asked and answered there with its citations and trace. (`src/__tests__/qa-widget.test.tsx`; also checked in Chrome on the Digest)
- [x] The Q&A page shows the chat with no button. A topic chosen in the widget is still there on the Q&A page. (same file; in Chrome, an answer given in the widget was still there on the Q&A page)
- [x] Opening moves focus into the widget, and closing returns it to the button. Arabic and the existing Q&A tests pass. (67 frontend tests; in Chrome, the button and widget sit bottom-left in Arabic)
