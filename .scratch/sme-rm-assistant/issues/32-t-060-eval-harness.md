# 32: T-060 Eval harness

**Task:** T-060 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-060-eval-harness)

**Delivers:** FR-132, SC-004

**Blocked by:** 20 (T-042)

**Status:** done

## What to build

- `eval/eval_set.yaml`: about 20 items, the predefined questions plus paraphrases, for each role, with the expected passage IDs.
- `run_eval.py` measures hit rate in the top 5, citation faithfulness, correct refusals and restricted-passage leaks. Results go to `eval_runs` and `report.json`, and the job exits non-zero below the thresholds.
- The `eval` profile and `make eval`.

## Acceptance criteria

- [x] `make eval` prints the metrics and fails when a threshold is lowered on purpose. (`python scripts/dev.py eval --min-similarity 0.30` fails, exit 1, on P-06; `tests/acceptance/test_eval_harness.py`, `tests/unit/test_eval_scoring.py`)

## Comments

- At the default 0.50 the eval fails today, on P-05 as an RM (best similarity 0.49). That is what T-061 (ticket 33) calibrates; its test asserts SC-004 passes.
