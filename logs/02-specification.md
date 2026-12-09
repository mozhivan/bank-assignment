# Phase 02: Specification

**Goal:** write the prototype's spec (what and why) before any plan or code, as the source of truth for both deliverables.
**Outputs:** [`specs/spec.md`](../specs/spec.md)
**Status:** Done. Approved by the user on 2026-12-09.

**Summary:** `spec.md` is drafted in the GitHub Spec Kit style. It has 8 user stories, about 80 numbered functional requirements, 9 non-functional requirements and 7 success criteria, plus the Alert rules, the synthetic data set, 12 Reference Documents, 14 predefined questions and 3 sample Meeting Notes.

---

### 2026-12-08 · CHOICE · Spec Kit structure with stable requirement IDs
**By:** Claude · **Refs:** [`specs/spec.md`](../specs/spec.md)

Every requirement has an ID (FR-, NFR-, SC-, AS-). Tests will be named after these IDs and tasks will list them, so each part of the code can be traced back to the spec. Technology appears only in §11 Constraints, which points to the ADRs.

### 2026-12-08 · CHOICE · Defaults chosen while drafting, flagged for review
**By:** Claude · **Refs:** [`specs/spec.md` §15](../specs/spec.md)

Eight choices weren't covered by the design review and are listed for the user to accept or change. They include:
- a Team Lead can view but not approve an RM's Drafts
- the Digest scoring weights
- the Digest is built on first request each day, not by a scheduled job
- RD-12 contains a planted prompt-injection line to show quarantine during ingestion, with a matching question, PQ-14
- emails exclude internal content
- the approval writes to the CRM and the outbox succeed or fail together

### 2026-12-08 · CHOICE · Edge cases built into the demo data
**By:** Claude · **Refs:** spec §8, PQ-12 to PQ-14; §9, MN-3

The predefined questions include a "not found" refusal, a blocked injection attempt and a quarantined document line. Sample MN-3 contains an Emirates ID and a phone number to show masking. Each guardrail therefore has a visible moment in the demo.

### 2026-12-08 · DECISION · Implementation logs kept per phase
**By:** User · **Refs:** [`logs/README.md`](./README.md)

Claude keeps short per-phase logs of decisions, choices, problems and blockers throughout implementation, so the full life cycle can be shown later.

### 2026-12-08 · OPEN · `spec.md` waiting for the user's review
**By:** Claude

Links from `spec.md` to `plan.md` and `tasks.md` point to files that don't exist yet. They will be written in Phase 03 once the spec is approved.

### 2026-12-09 · DECISION · Seed once; only reset re-seeds
**By:** User · **Refs:** spec AS-8.1a, AS-8.2, FR-100–FR-104, FR-084

A second "up" must not seed or ingest again: that would create duplicate records and waste time. Seeding records when it completed, and only "reset" wipes the data and seeds again.

### 2026-12-09 · CHOICE · Warn when seeded dates go stale, and apply seed-once to ingestion too
**By:** Claude · **Refs:** spec AS-8.2a, FR-104, FR-084

Seeding once conflicts with dates being relative to the seed day: weeks later, Alerts drift (for example, a Facility due to expire passes its date). Rather than re-seeding silently, "up" warns when the seed is more than 7 days old and suggests "reset". Claude applied the same skip-if-already-done rule to ingestion on "up", which follows the user's point about avoiding unnecessary jobs.

### 2026-12-09 · DECISION · Password sign-in plus a "Demo only" quick sign-in
**By:** User · **Refs:** spec AS-1.1–AS-1.1d, FR-001, FR-006, FR-007

The sign-in page has a username and password form, with a default demo password for the seeded accounts, and also the one-click "Sign in as" panel labelled Demo only.

### 2026-12-09 · CHOICE · Quick sign-in can be switched off; failed sign-ins get a generic message
**By:** Claude · **Refs:** spec FR-006, AS-1.1b, AS-1.1d

The Demo only panel is controlled by a configuration switch, so the same build can show that it would be disabled outside a demo. A wrong password gives a message that doesn't say which part was wrong, and is audited. Passwords are stored as salted hashes.

### 2026-12-09 · DECISION · Upload limit 800 KB; performance targets measured, not tuned
**By:** User · **Refs:** spec FR-031, NFR-003, NFR-004, SC-001

The transcript upload limit is raised to 800 KB. Response and start-up targets are only measured and reported in the first implementation, and a miss is logged as a PROBLEM. Effort goes to the main points of the assignment, not to tuning.

### 2026-12-09 · DECISION · The other six drafting choices accepted
**By:** User · **Refs:** spec §15.1

The user's review raised no objection to choices 1–5 and 8, so they stand as drafted.

### 2026-12-09 · DECISION · A refresh command for seed data
**By:** User · **Refs:** spec AS-8.2b, FR-105, FR-141

A separate command re-seeds the data with today's dates, so Alerts are current again before a demo without a full reset.

### 2026-12-09 · CHOICE · Refresh is narrower than reset
**By:** Claude · **Refs:** spec FR-105, AS-8.2a

Refresh re-seeds only the CRM and core banking data and clears the Digest cache. It keeps the knowledge base, so nothing is re-ingested, and keeps the assistant's history (Drafts, traces, audit log). Deterministic seeding keeps record identifiers the same, so that history still points at the right Customers. Reset stays as the full wipe. The stale-data warning now suggests refresh.

### 2026-12-09 · MILESTONE · `spec.md` approved
**By:** User · **Refs:** [`specs/spec.md`](../specs/spec.md)

The spec is approved after one round of review: seed once, a refresh command, two ways to sign in, an 800 KB upload limit, and performance targets that are measured but not tuned. Phase 03 (planning) begins.
