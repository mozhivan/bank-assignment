# 28: T-054 Follow-up, Drafts and Outbox pages

**Task:** T-054 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-054-follow-up-drafts-and-outbox-pages)

**Delivers:** US-4 (UI), AS-4.1, NFR-008

**Blocked by:** 24 (T-050), 22 (T-044), 26 (T-052)

**Status:** ready-for-agent

## What to build

- Customer and Contact pickers and the meeting date.
- `NotesInput` with Paste, Upload and Dictate tabs. Dictate uses the browser's speech recognition and is hidden when unsupported.
- `DraftEditor`: editable Call Report, Tasks and email, with Approve and Reject, read-only for a Team Lead.
- A list of pending Drafts and the Outbox page.

## Acceptance criteria

- [ ] MN-1 runs end to end in the UI through approval to the Outbox, the reject path writes nothing, and dictation works in Chrome (checked by hand).

## Human checks

**Not blocking.** Dictation in Chrome is checked by hand (AS-4.1c). Log it as OPEN; T-066 repeats the check.
