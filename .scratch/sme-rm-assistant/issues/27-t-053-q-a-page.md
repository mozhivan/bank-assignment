# 27: T-053 Q&A page

**Task:** T-053 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-053-qa-page)

**Delivers:** US-3 (UI), AS-3.1 to AS-3.3

**Blocked by:** 24 (T-050), 20 (T-042), 26 (T-052)

**Status:** done

## What to build

- `QuestionPicker` grouped by topic, `AnswerStream` over SSE, `CitationPopover` (document, section, version, effective date), follow-up chips, and the refusal and block messages.

## Acceptance criteria

- [x] Every predefined question can be clicked through in the UI with citations, follow-ups and traces. (`src/__tests__/qa.test.tsx`; all 14 questions were also clicked through the page against the running stack, as an RM and as the Team Lead)
