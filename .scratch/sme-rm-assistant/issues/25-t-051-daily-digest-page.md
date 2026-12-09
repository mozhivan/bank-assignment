# 25: T-051 Daily Digest page

**Task:** T-051 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-051-daily-digest-page)

**Delivers:** US-2 (UI), AS-1.4

**Blocked by:** 24 (T-050), 19 (T-041)

**Status:** done

## What to build

- `DigestEntryCard`: Alert chips coloured by severity, the key figures, the reason, talking points and a trace button. A line counting Customers with no action. An RM selector for a Team Lead.

## Acceptance criteria

- [x] The seeded Digest shows correctly for both RMs and for the Team Lead. (`src/__tests__/digest.test.tsx`; the three real seeded Digests were also rendered once, in both languages)
