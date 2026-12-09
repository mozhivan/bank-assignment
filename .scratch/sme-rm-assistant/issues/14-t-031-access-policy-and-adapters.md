# 14: T-031 Access policy and adapters

**Task:** T-031 · **Track:** track-c · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-031-access-policy-and-adapters)

**Delivers:** FR-002, FR-003, FR-005, AS-1.2, AS-1.3, NFR-005

**Blocked by:** 13 (T-030)

**Status:** ready-for-agent

## What to build

- The `Principal` dependency, `AccessPolicy` (plan §5.1), and `CrmAdapter`, `CoreBankingAdapter` and `KnowledgeAdapter`. Every read method checks the principal first.
- `/customers` and `/customers/{id}`.

## Acceptance criteria

- [ ] RM A can't reach any of RM B's Customers through the API or an adapter call, each refusal is audited with no data returned, and a Team Lead can see both Portfolios.
