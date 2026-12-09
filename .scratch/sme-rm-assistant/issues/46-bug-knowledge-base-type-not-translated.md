# 46: Knowledge Base document types stay English in Arabic

**Task:** bug (found in T-066, 2026-12-10) · **Track:** change · **Source:** [`logs/05-prototype-build.md`](../../../logs/05-prototype-build.md) (PROBLEM "Small content and wording issues…")

**Delivers:** FR-110, AS-6.1

**Blocked by:** none

**Status:** done

## What's wrong

In Arabic, the Knowledge Base translates the status and access level, but the type column shows the raw English value (Policy, Procedure, Product Sheet, Pricing, Standard, FAQ). `KnowledgeBasePage.tsx` renders `d.type` as English, left to right.

## What to build

- Translate the six document types through i18n, the same way as the status and access level. Titles and document content stay English (FR-111).
- Add the Arabic strings, and include them in the native-speaker review.

## Acceptance criteria

- [x] A frontend test: in Arabic, each document type is shown translated, while the titles stay English. (`arabic.test.tsx`, ticket 46 test; titles are still covered by the AS-7.1 Knowledge Base test)
