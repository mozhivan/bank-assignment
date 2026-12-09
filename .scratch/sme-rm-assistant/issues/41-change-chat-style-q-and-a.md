# 41: Chat-style Policy & Product Q&A

**Task:** change request (user, 2026-12-09) · **Track:** change · **Source:** [`specs/spec.md`](../../../specs/spec.md) AS-3.1, FR-020 as amended

**Delivers:** AS-3.1, FR-020 (amended); AS-3.2 to AS-3.5, AS-3.8, FR-021, FR-026, FR-027 kept

**Blocked by:** 27 (T-053)

**Status:** done

## What to build

- A visual change only: the same catalogue, the same `/api/qa/ask` stream, the same answers, citations, refusals, blocks and traces.
- The page becomes a chat window. The assistant greets and offers the topics as quick replies; the chosen topic appears as the user's message, and the assistant offers that topic's questions; the chosen question appears as the user's message, and the answer streams in as the assistant's message with its citations, sources and trace button.
- After each answer: its follow-up questions, other questions in the same topic, and "Change topic" as quick replies. Earlier messages stay in the conversation.
- There is still no free-text input (FR-021). Arabic, right to left, and keyboard use as before.

## Acceptance criteria

- [x] Every predefined question can be reached through the chat (topic, then question) and answered with citations, follow-ups and a trace, as before. (`src/__tests__/qa.test.tsx`; also all 14 questions clicked through the chat against the running stack as an RM and as the Team Lead)
- [x] Arabic, keyboard-only use and the existing Q&A behaviours still pass their tests. (`arabic.test.tsx`, `accessibility.test.tsx`, `qa.test.tsx`: 63 frontend tests, locally and in the test container)
