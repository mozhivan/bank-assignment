# 13: T-030 Sign-in and sessions

**Task:** T-030 · **Track:** track-c · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-030-sign-in-and-sessions)

**Delivers:** FR-001, FR-006, FR-007, AS-1.1, AS-1.1a, AS-1.1b, AS-1.1c, AS-1.1d, AS-1.5

**Blocked by:** 04 (T-005), 07 (T-010)

**Status:** ready-for-agent

## What to build

- `auth/`: argon2 checks, a sessions table, `HttpOnly`/`SameSite=Strict` cookies, idle expiry, `/auth/config`, `/auth/login`, `/auth/demo-login` (404 when switched off), `/auth/logout` and `/me`.
- Audit events for sign-in success and failure (with the method), and for sign-out.

## Acceptance criteria

- [ ] The acceptance tests for every AS listed here pass, with quick sign-in both on and off.
