# 38: T-066 Final manual verification

**Task:** T-066 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-066-final-manual-verification)

**Delivers:** SC-001, SC-007, AS-4.1c, AS-8.5

**Blocked by:** 35 (T-063), 37 (T-065)

**Status:** ready-for-human

## What to build

- A fresh clone, then `make up`, then the full demo script. Do it again with the network disconnected. Test dictation in Chrome, and both language modes.
- Log the results. Hand over to P-09.

## Acceptance criteria

- [ ] Every SC passes or has a logged PROBLEM that the user has seen.

## Human checks

**Blocking: the whole ticket is manual.** A fresh clone, the demo script with and without the network, Chrome dictation, and both languages are checked by the user. An agent may prepare a checklist in the ticket, but the ticket stays `ready-for-human` until the user reports the results.
