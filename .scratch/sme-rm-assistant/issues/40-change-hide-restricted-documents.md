# 40: Hide Restricted Documents from the Knowledge Base page

**Task:** change request (user, 2026-12-09) · **Track:** change · **Source:** [`specs/spec.md`](../../../specs/spec.md) AS-6.1, AS-6.2 as amended

**Delivers:** AS-6.1, AS-6.2 (amended)

**Blocked by:** 29 (T-055)

**Status:** done

## What to build

- The Knowledge Base page lists no Restricted Document, for any role. The Team Lead no longer sees RD-10 there either; an RM no longer sees its title.
- Q&A is unchanged: the Team Lead's PQ-09 answer still cites RD-10 (AS-3.7), and traces still count restricted passages excluded for an RM (FR-004).
- The API keeps its current answer (plan §7); the backend test that pins it is renamed after FR-004, since AS-6.2 now describes the page.

## Acceptance criteria

- [x] Neither role sees RD-10, or any trace of it, on the Knowledge Base page; every other document still shows. (`src/__tests__/knowledge-base.test.tsx`, AS-6.1 and AS-6.2 for both roles)
- [x] The Team Lead's PQ-09 answer still cites RD-10. (backend unchanged; `tests/acceptance/test_us3_qa.py` AS-3.7 passes)
