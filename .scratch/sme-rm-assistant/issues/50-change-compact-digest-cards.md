# 50: Compact Daily Digest cards in two columns

**Task:** change request (user, 2026-12-10) · **Track:** change · **Source:** [`specs/spec.md`](../../../specs/spec.md) AS-2.1, AS-2.2, AS-2.5, AS-2.6; [`specs/plan.md`](../../../specs/plan.md) §8

**Delivers:** AS-2.1, AS-2.2, AS-2.5, AS-2.6, FR-016, FR-110 kept (a visual change only); plan §8 (the Digest page) as amended

**Blocked by:** none

**Status:** done

## Why

- Each Digest card is full page width and roomy. On a laptop the page shows only two or three Customers at a time.
- The user wants smaller cards, a tidier look, and the cards in two columns.

## What to build

A visual change only. The same Customers, Alerts, figures, reasons, talking points, ranking, summary line and trace button, with no backend change.

- **Layout:** the ranked list becomes a two-column grid on wide screens (`lg` and up), and one column below that.
  - The list stays an `<ol>` in rank order, so screen readers and the Tab key follow the ranking.
  - Cards fill row by row: 1 and 2 on the first row, 3 and 4 on the next. The rank number makes the order plain at a glance.
  - Cards in a row line up at the top and don't stretch to the same height.
- **A smaller card:**
  - **Spacing:** less padding and smaller gaps. The trade name is one size smaller.
  - **Header:** the rank shows as a small round badge, with the trade name and Customer code beside it. Exposure moves to a quiet second line or the header's end, whichever fits.
  - **Alerts:** each Alert chip keeps its type, severity and figures, laid out tighter. Long figures wrap inside the card.
  - **Reason and talking points:** still always visible (AS-2.2), in smaller text with tighter spacing.
  - **Trace button:** "Show reasoning trace" stays in a compact footer.
- **A little prettier:**
  - Each card gets a thin accent on its start edge in the colour of its highest Alert severity, using the same High, Medium and Low colours as the chips.
  - Use a consistent card radius and shadow, and a hover shadow. Severity colours keep WCAG AA contrast.
  - The "N of M Customers need no action today" line (FR-016) is restyled to match. Its wording stays.
  - The Team Lead's RM picker sits neatly in the page header at every width.
- **Arabic:** the grid and the accent edge mirror (logical `start`/`end` classes only). Reasons and talking points stay English, left to right (AS-7.2).
- **Plan:** §8's description of the Digest page is updated.

## Acceptance criteria

- [x] At `lg` width and above, the Digest shows two columns of cards in rank order (row by row). Below `lg`, it shows one column. The `<ol>` order is the rank order.
- [x] Every card still shows each Alert's type, severity and figures, the reason, the talking points and the trace button. The existing Digest, Arabic and accessibility tests pass, and new tests cover the rank badge and the severity accent.
- [x] In Chrome, as an RM and as the Team Lead, in English and Arabic, at least four Customers are visible without scrolling on a 1440×900 window, and nothing overflows its card.
- [x] Plan §8 matches, and the log has a MILESTONE entry.

## Human checks

Non-blocking: the user looks at the new Digest and says whether the look is right. Agents log this as OPEN and carry on.

## Comments

**2026-12-10, Claude:**
- **Viewport:** the Chrome check ran in a 1536×695 view, shorter than the 1440×900 the criterion names. Even so, four cards were fully visible.
- **Open:** the user's look at the new Digest is logged as OPEN and doesn't block anything.
