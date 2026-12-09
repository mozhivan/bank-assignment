# 07: T-010 Synthetic data generators and scenarios

**Task:** T-010 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-010-synthetic-data-generators-and-scenarios)

**Delivers:** FR-100, FR-101, FR-103, NFR-002, spec §7.1

**Blocked by:** 04 (T-005)

**Status:** ready-for-agent

## What to build

- `seed/` builds:
  - fixed UUIDv5 IDs from business keys
  - 3 users with argon2 hashes of `DEMO_PASSWORD`
  - about 14 hand-written scenario Customers covering every Alert Type at least twice, with at least 1 Customer that has 2 or more Alerts and at least 3 with no Alerts per RM
  - Faker filler Customers
  - Contacts, accounts, 120 days of transactions with injected unusual payments, Facilities, KYC Reviews, news items, and past Call Reports and Tasks
- Every date is `seed_day + offset`.

## Acceptance criteria

- [ ] A unit test seeds twice with the same seed day and gets identical rows.
- [ ] A test on the seeded data confirms the §7.1 distribution.
