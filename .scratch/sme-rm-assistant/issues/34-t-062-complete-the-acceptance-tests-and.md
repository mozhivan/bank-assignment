# 34: T-062 Complete the acceptance tests and the coverage report

**Task:** T-062 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-062-complete-the-acceptance-tests-and-the-coverage-report)

**Delivers:** FR-130, SC-005, SC-006, SC-003

**Blocked by:** 19 (T-041), 20 (T-042), 21 (T-043), 22 (T-044), 23 (T-045), 31 (T-057)

**Status:** done

## What to build

- Fill the gaps the coverage report shows, and list the manual checks (AS-4.1c dictation, AS-8.5 offline).

## Acceptance criteria

- [x] `make test` is green and the coverage report shows every FR as covered or manual. (293 backend and 64 frontend tests pass; every FR is covered except FR-142, the CI workflow that T-064 (ticket 36) delivers next in this run. `tests/unit/test_requirement_coverage.py` lists it, with NFR-003, NFR-004 and SC-001, as awaiting its ticket, and fails if anything else is missing.)
