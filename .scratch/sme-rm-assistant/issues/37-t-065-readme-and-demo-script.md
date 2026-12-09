# 37: T-065 README and demo script

**Task:** T-065 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-065-readme-and-demo-script)

**Delivers:** SC-001, NFR-007

**Blocked by:** 34 (T-062)

**Status:** done

## What to build

- Prerequisites (Docker, WSL `make` or Corepack pnpm), the one-command start, all commands in their three forms, the demo password and quick sign-in switch, the URLs, the offline-check steps, and the plan §14 production differences.
- A 10-minute **demo script** that walks the US-1 to US-6 flows in order.

## Acceptance criteria

- [x] Following the README from a fresh copy gets to a working demo. (`make timings --cold` ran the README's `up` on fresh volumes with every image rebuilt without the build cache: healthy in 82 s, seeded and ingested by bootstrap. The demo script's steps were checked against the running app's data and code; `tests/unit/test_readme.py` keeps the commands, URLs, password and users in step. A literal fresh clone with the network off is T-066.)
