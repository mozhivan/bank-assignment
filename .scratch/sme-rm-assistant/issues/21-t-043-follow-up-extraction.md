# 21: T-043 Follow-up extraction

**Task:** T-043 · **Track:** track-d · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-043-p-follow-up-extraction)

**Delivers:** FR-031, FR-032, FR-033, FR-034, FR-035, AS-4.2, AS-4.3, AS-4.7

**Blocked by:** 16 (T-033), 17 (T-034)

**Status:** ready-for-agent

## What to build

- MN-1 to MN-3 scripts with hashes of their normalised text, `llm/heuristics.py` (sentence classifier, `dateparser` relative to the meeting date, email template), and product linking from RD-06 to RD-09. `POST /followup/upload` (`.txt`/`.vtt`, 800 KB or less).

## Acceptance criteria

- [ ] Each sample gives its scripted Drafts, a free-form note gives sensible schema-valid Drafts with resolved dates, MN-3's Emirates ID and phone number are masked in the trace, and an upload over 800 KB is refused.
