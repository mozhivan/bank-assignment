"""The CI workflow (FR-142, plan §13): on every push and pull request, build the images, run the
`test` and `eval` profiles through the wrapper, and keep the reports. Read from the repository,
mounted at REPO_ROOT in the test container."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

REPO = Path(os.environ["REPO_ROOT"]) if "REPO_ROOT" in os.environ else Path(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def workflow() -> dict:
    return yaml.safe_load((REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


def steps_of(workflow: dict) -> list[dict]:
    [job] = workflow["jobs"].values()
    return job["steps"]


def test_FR_142_ci_runs_on_every_push_and_pull_request(workflow):
    triggers = workflow[True] if True in workflow else workflow["on"]  # YAML 1.1 reads `on` as True
    assert {"push", "pull_request"} <= set(triggers)
    assert workflow["permissions"] == {"contents": "read"}


def test_FR_142_ci_builds_the_images_then_runs_the_test_and_eval_profiles_through_the_wrapper(workflow):
    steps = steps_of(workflow)
    uses = [s.get("uses", "").split("@")[0] for s in steps]
    runs = [s.get("run", "") for s in steps]
    assert uses.index("actions/checkout") < uses.index("docker/setup-buildx-action") < uses.index("docker/bake-action")
    bake = steps[uses.index("docker/bake-action")]["with"]
    assert {"tests-backend", "tests-frontend", "eval"} <= {t.strip() for t in bake["targets"].split(",")}
    test_step = next(i for i, r in enumerate(runs) if "make test" in r)
    eval_step = next(i for i, r in enumerate(runs) if "make eval" in r)
    assert uses.index("docker/bake-action") < test_step < eval_step
    # A failing suite or a missed SC-004 threshold must fail the job, even through `tee`.
    assert all("set -o pipefail" in runs[i] for i in (test_step, eval_step))


def test_FR_142_ci_keeps_the_test_and_eval_reports_even_when_a_step_fails(workflow):
    upload = next(s for s in steps_of(workflow) if s.get("uses", "").startswith("actions/upload-artifact"))
    assert upload["if"] == "always()"
    assert {"test-report.txt", "eval-report.txt", "prototype/backend/eval/report.json"} <= set(upload["with"]["path"].split())
