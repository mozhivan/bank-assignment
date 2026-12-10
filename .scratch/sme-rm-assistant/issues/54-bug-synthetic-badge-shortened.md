# 54: Bug: the synthetic-data badge reads only "Prototype" below 1024 px

**Task:** bug found by ticket 39 (MT-36) · **Track:** change · **Source:** [`docs/testing/manual-test-cases.md`](../../../docs/testing/manual-test-cases.md) MT-36; [`specs/spec.md`](../../../specs/spec.md) NFR-007

**Delivers:** NFR-007 at every width that NFR-008 supports

**Blocked by:** none

**Status:** ready-for-agent

## What's wrong

- **NFR-007** asks for a persistent "Prototype: synthetic data" badge.
- **Ticket 51** made the header fit a 360 px phone by showing "Prototype" alone below `lg` (1024 px). So on a phone or a tablet, nothing on screen says the data is synthetic, and neither does the badge's accessible name.
- **Found by:** MT-36 in the ticket 39 run, 2026-12-10. The badge reads "Prototype" at 360, 390 and 768 px, and "Prototype: synthetic data" at 1024 and 1440 px.

## What to build

- The full text "Prototype: synthetic data" shows at every width, in English and in Arabic ("نموذج أولي: بيانات تجريبية").
- **From `md`:** keep the badge in the header, with the full text. Check that the tablet header still fits at 768 px.
- **Below `md`:** if the full badge doesn't fit the phone header, show it on its own line in the header, for example above the page menu, rather than shortening it. Only one badge is visible at a time, so a screen reader hears it once.
- Remove `app.syntheticBadgeShort` from both language files if nothing uses it any more.

## Acceptance criteria

- [ ] MT-36 (`scripts/browser_check.py`) passes: the badge reads "Prototype: synthetic data" at 360, 390, 768, 1024 and 1440 px.
- [ ] MT-32 still passes: no page scrolls sideways at 360, 390 or 768 px, in English or Arabic.
- [ ] A frontend test shows the full badge text, and the existing tests pass.
- [ ] `08-mobile.png` is retaken with the fix, and the test case file records the new MT-36 result.
- [ ] The log has a MILESTONE entry.

## Human checks

None.
