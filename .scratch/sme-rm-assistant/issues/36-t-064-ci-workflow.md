# 36: T-064 CI workflow

**Task:** T-064 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-064-p-ci-workflow)

**Delivers:** FR-142

**Blocked by:** 34 (T-062), 32 (T-060)

**Status:** done

## What to build

- `.github/workflows/ci.yml` (plan §13).

## Acceptance criteria

- [x] The workflow file passes `actionlint`, or a careful read if `actionlint` isn't available, and runs `make test` and `make eval`. (`rhysd/actionlint` in Docker: no findings; `tests/unit/test_ci_workflow.py`)
- [x] It's activated when a remote exists. (`origin` exists: run 48391028186 on `3cc9569` passed in 5m 37s, with 302 backend tests, the frontend tests, coverage 135 covered, 3 manual, 0 missing, and the eval passing SC-004; the reports were uploaded)

## Human checks

**Not blocking.** The remote exists (`origin`, private GitHub repo), so the workflow is active once pushed. Check the first run with `gh run list`; on Windows `gh` is at `/c/Program Files/GitHub CLI/gh.exe`.
