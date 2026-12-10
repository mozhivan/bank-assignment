# 38: T-066 Final manual verification

**Task:** T-066 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-066-final-manual-verification)

**Delivers:** SC-001, SC-007, AS-4.1c, AS-8.5

**Blocked by:** 35 (T-063), 37 (T-065)

**Status:** done

## What to build

- A fresh clone, then `make up`, then the full demo script. Do it again with the network disconnected. Test dictation in Chrome, and both language modes.
- Log the results. Hand over to P-09.

## Acceptance criteria

- [x] Every SC passes or has a logged PROBLEM that the user has seen.

## Human checks

**Blocking: the whole ticket is manual.** A fresh clone, the demo script with and without the network, Chrome dictation, and both languages are checked by the user. An agent may prepare a checklist in the ticket, but the ticket stays `ready-for-human` until the user reports the results.

## Checklist (prepared by Claude at the end of run 6; for the user to work through)

A fresh clone shares the Compose project name `rm-assistant` with your working copy, so it would reuse the same data volumes. To start truly fresh, stop and wipe first, from the working copy: `python scripts/dev.py down -v`. This deletes the demo databases; they are rebuilt from the seed.

1. **Fresh clone (SC-001, NFR-004).** `git clone` the repo into a new folder, `cd` into it, then `make up` (WSL) or `pnpm run up`. Note the time to the printed URLs. Run `up` again: seeding and ingestion are reported as skipped.
2. **Demo script, online (SC-002, SC-003, SC-006).** Follow the README's demo script, steps 1 to 6, at http://localhost:8080.
3. **Offline (SC-007, AS-8.5, NFR-001).** Disconnect the network. Reload the app and walk the demo script again, including a Q&A answer with a citation, a Follow-up approval, a trace and the telemetry dashboard. Reconnect.
4. **Dictation in Chrome (AS-4.1c).** Follow-up, then the Dictate tab, and allow the microphone. Speak two sentences: the text should appear in the notes box, and the notes should still submit. In a browser without speech recognition, such as Firefox, the Dictate tab is hidden.
5. **Both languages (US-7).** Switch to العربية on each page: right to left, and everything translated, while answers, document text and Drafts stay English, left to right. Reload: the language is kept. This includes looking at the Q&A chat in Arabic.
6. **Checks already automated** (no action needed, for reference):
   - `make test` and `make eval` pass. SC-004 is met at `QA_MIN_SIMILARITY=0.475`, and SC-005 is met.
   - `make timings` misses two targets, already logged as PROBLEMs: Q&A first token p95 5.0 s against 1.5 s, and Follow-up Drafts p95 4.0 s against 3 s.

Report each step as passed or with what went wrong. Claude logs the results, and each failure becomes a PROBLEM you have seen.

## Comments

**2026-12-10, Claude (run in Chrome at the user's request):**
- **Done:** steps 1 (36 s, then skipped on the second `up`), 2 and 5 pass.
- **Still for the user:**
  - Step 3: disconnect the network and walk the demo. Claude only confirmed that every resource is local.
  - Step 4: speak into Dictate in Chrome. Claude only confirmed the tab is offered.
  - The native-speaker review of the Arabic wording.
- **Found:**
  - The business date is UTC, so the Digest is a day behind Dubai between 00:00 and 04:00.
  - Four small content issues.
  - Both are logged as PROBLEMs in `logs/05-prototype-build.md` and wait for the user to see them.

**2026-12-10, the user:**
- Steps 3 (offline) and 4 (dictation in Chrome) pass.
- The user chose to skip the native-speaker review of the Arabic wording.
- The UTC date and the four small issues were fixed in tickets 42 to 46. The two missed timing targets stay as PROBLEMs the user has seen.
- Ticket closed.
