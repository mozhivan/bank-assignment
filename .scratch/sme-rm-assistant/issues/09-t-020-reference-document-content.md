# 09: T-020 Reference Document content

**Task:** T-020 · **Track:** track-b · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-020-reference-document-content)

**Delivers:** FR-073, FR-074, spec §7.2 and §8 (source facts)

**Blocked by:** None (can start immediately)

**Status:** done

## What to build

- `docgen/content/RD-01.yaml` to `RD-12.yaml`: metadata, plus sections with the synthetic facts that every predefined answer needs. Overdraft v1 and v2 differ in limits. RD-10 is restricted. RD-12 contains the planted override line.
- Write the scripted answer quotes (used in T-042) alongside, so the quotes and the documents agree.

## Acceptance criteria

- [x] Every PQ in spec §8 has its facts in the expected RD sections (`tests/unit/test_reference_content.py`).
- [x] The user has looked through a sample of the content for plausibility (not blocking; see Comments).

## Human checks

**Not blocking.** The user looks through a sample of the content for plausibility. Log it as OPEN in `logs/` and close the ticket; T-021 doesn't wait for the review.

## Comments

- 2026-12-09 (Claude): content and scripts are in. For the plausibility check, a good sample is `prototype/docgen/content/RD-02.yaml` (overdraft v2, against v1 in `RD-01.yaml`), `RD-09.yaml` and `RD-10.yaml` (pricing grid and the restricted exceptions), and `RD-12.yaml` (the planted line in Q6). The scripted answers are in `prototype/backend/app/llm/scripts/qa/`. Logged as OPEN in `logs/05-prototype-build.md`.
- 2026-12-09 (user): reviewed the sample (RD-01 against RD-02, RD-09, RD-10, RD-12 and the scripted answers): looks fine, no edits.
