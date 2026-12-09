# 45: "Not found in CBD policy" is repeated in its own message

**Task:** bug (found in T-066, 2026-12-10) · **Track:** change · **Source:** [`logs/05-prototype-build.md`](../../../logs/05-prototype-build.md) (PROBLEM "Small content and wording issues…")

**Delivers:** AS-3.4, FR-024 (wording only)

**Blocked by:** none

**Status:** done

## What's wrong

For a not-found answer, the chat shows the title "Not found in CBD policy" (`qa.notFound` in `AnswerStream.tsx`). The text below it, from `app/agents/qa_agent.py`, starts with the same phrase: "Not found in CBD policy: no Reference Document covers this question…".

## What to build

- Show the phrase once. Keep the backend text as it is, since the eval and FR-024's tests match it, and drop the frontend title. Or keep the title and strip the duplicated prefix when displaying.
- Check the Arabic view as well.

## Acceptance criteria

- [x] A frontend test: a not-found answer shows "Not found in CBD policy" exactly once, together with the policy owner. (`qa.test.tsx` AS-3.4)
- [x] AS-3.4's backend tests and the eval are unchanged and pass. (the backend wasn't touched)
