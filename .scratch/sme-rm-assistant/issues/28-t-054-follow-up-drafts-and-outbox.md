# 28: T-054 Follow-up, Drafts and Outbox pages

**Task:** T-054 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-054-follow-up-drafts-and-outbox-pages)

**Delivers:** US-4 (UI), AS-4.1, NFR-008

**Blocked by:** 24 (T-050), 22 (T-044), 26 (T-052)

**Status:** done

## What to build

- Customer and Contact pickers and the meeting date.
- `NotesInput` with Paste, Upload and Dictate tabs. Dictate uses the browser's speech recognition and is hidden when unsupported.
- `DraftEditor`: editable Call Report, Tasks and email, with Approve and Reject, read-only for a Team Lead.
- A list of pending Drafts and the Outbox page.

## Acceptance criteria

- [x] MN-1 runs end to end in the UI through approval to the Outbox, the reject path writes nothing (`src/__tests__/follow-up.test.tsx`; also run through the page against the stack and checked in the CRM)
- [ ] Dictation works in Chrome (checked by hand: not blocking, logged as OPEN; T-066 repeats it)

## Human checks

**Not blocking.** Dictation in Chrome is checked by hand (AS-4.1c). Log it as OPEN; T-066 repeats the check.

## Comments

- 2026-12-09 (Claude): dictation is built on `webkitSpeechRecognition` and tested with a stand-in, but only a person can check it in real Chrome with a microphone. To check: sign in as an RM, open Post-Meeting Follow-up, choose the Dictate tab, Start dictating, say two sentences in English, Stop; the sentences should appear in Meeting Notes, editable. In Firefox the Dictate tab should not appear. Logged as OPEN in `logs/05-prototype-build.md`.
