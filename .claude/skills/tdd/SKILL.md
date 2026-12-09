---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** Before writing any test, write down the seams under test. No test is written at an unagreed seam. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.

<!-- Adapted locally: in this repo the seams were agreed in the plan, so the loop doesn't stop to ask. -->
In this repo the seams are already agreed in `specs/plan.md` §11, so don't ask the user about them:

- **Acceptance tests** go through the HTTP API with httpx, against real Postgres in the `*_test` databases, using the mock model. One test per acceptance scenario or requirement, named after its spec ID: `test_AS_3_6_superseded_version_excluded`, `test_FR_024_...`. The coverage matrix reads these names.
- **Unit tests** cover the pure parts plan §11 lists: Alert rules and scoring (hand-worked cases), reciprocal rank fusion, each guardrail, date resolution, chunking, sample matching, mock routing, and byte-identical document generation.
- **Frontend** component tests use Vitest and React Testing Library (FR-131).
- The ticket's `Delivers:` line says which spec IDs need a test.

If a ticket needs a seam that §11 doesn't cover, pick the narrowest public interface, give it a one-line note on what it catches and what it misses, and log it as a CHOICE in `logs/`. Ask the user only when you are running interactively, not inside `/implement-spec`.

When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), follow the module boundaries in `specs/plan.md` §4 and §5 and the ADRs in `docs/adr/`.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** It belongs to the review stage (see the `review-mp` skill), not the red → green implementation cycle.
