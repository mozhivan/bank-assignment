# 24: T-050 Sign-in page and session handling

**Task:** T-050 · **Track:** track-e · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-050-sign-in-page-and-session-handling)

**Delivers:** US-1 (UI), AS-1.1, AS-1.1a to AS-1.1d, AS-1.5

**Blocked by:** 05 (T-006), 13 (T-030)

**Status:** done

## What to build

- Password form, the "Demo only" panel shown according to `/auth/config`, redirects for protected pages, the user menu with sign-out, and a message when a session expires.

## Acceptance criteria

- [x] Both sign-in paths work, a wrong password shows the generic message, and the panel disappears when the switch is off. (`src/__tests__/sign-in.test.tsx`)
