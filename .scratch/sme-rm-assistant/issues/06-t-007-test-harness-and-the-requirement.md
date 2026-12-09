# 06: T-007 Test harness and the requirement coverage report

**Task:** T-007 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-007-p-test-harness-and-the-requirement-coverage-report)

**Delivers:** FR-130 (infrastructure), FR-140 (`test` profile)

**Blocked by:** 03 (T-004), 04 (T-005), 05 (T-006)

**Status:** ready-for-agent

## What to build

- pytest with pytest-asyncio and an httpx app client. Fixtures for the `*_test` databases (migrate and truncate), and fixtures that sign in as each identity.
- `tests/coverage_matrix.py` collects the IDs in test names and compares them with the IDs in `spec.md`.
- Vitest with React Testing Library.
- `tests-backend` and `tests-frontend` services, and `make test`.

## Acceptance criteria

- [ ] `make test` runs a placeholder test in each suite and prints the coverage matrix, with every requirement shown as missing.
