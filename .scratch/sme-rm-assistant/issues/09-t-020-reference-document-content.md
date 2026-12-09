# 09: T-020 Reference Document content

**Task:** T-020 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-020-reference-document-content)

**Delivers:** FR-073, FR-074, spec §7.2 and §8 (source facts)

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

## What to build

- `docgen/content/RD-01.yaml` to `RD-12.yaml`: metadata, plus sections with the synthetic facts that every predefined answer needs. Overdraft v1 and v2 differ in limits. RD-10 is restricted. RD-12 contains the planted override line.
- Write the scripted answer quotes (used in T-042) alongside, so the quotes and the documents agree.

## Acceptance criteria

- [ ] Every PQ in spec §8 has its facts in the expected RD sections, and the user has looked through a sample of the content for plausibility.

## Human checks

**Not blocking.** The user looks through a sample of the content for plausibility. Log it as OPEN in `logs/` and close the ticket; T-021 doesn't wait for the review.
