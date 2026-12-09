# 32: T-060 Eval harness

**Task:** T-060 · **Track:** track-f · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-060-eval-harness)

**Delivers:** FR-132, SC-004

**Blocked by:** 20 (T-042)

**Status:** ready-for-agent

## What to build

- `eval/eval_set.yaml`: about 20 items, the predefined questions plus paraphrases, for each role, with the expected passage IDs.
- `run_eval.py` measures hit rate in the top 5, citation faithfulness, correct refusals and restricted-passage leaks. Results go to `eval_runs` and `report.json`, and the job exits non-zero below the thresholds.
- The `eval` profile and `make eval`.

## Acceptance criteria

- [ ] `make eval` prints the metrics and fails when a threshold is lowered on purpose.
