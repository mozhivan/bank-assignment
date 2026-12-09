"""Every requirement in spec.md is proved by a named test or listed as a manual check (FR-130, SC-005).

Reads the spec and the frontend tests from the repository, mounted read-only at REPO_ROOT in the
test container, and the backend tests from this image."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.coverage_matrix import MANUAL, build_matrix, collect_test_names, spec_ids

# The repository root: mounted at REPO_ROOT in the test container, four levels up on a host.
REPO = Path(os.environ["REPO_ROOT"]) if "REPO_ROOT" in os.environ else Path(__file__).resolve().parents[4]
BACKEND_TESTS = Path(__file__).resolve().parents[1]

# Requirements that a later ticket of the current run delivers, with that ticket. Each entry must
# still be missing: the ticket that covers it removes it here, so the list empties as the run ends.
AWAITING: dict[str, str] = {
    "FR-142": "T-064 CI workflow",
    "NFR-003": "T-063 timings report",
    "NFR-004": "T-063 timings report",
    "SC-001": "T-065 README and demo script",
}


@pytest.fixture(scope="module")
def rows():
    spec = REPO / "specs" / "spec.md"
    assert spec.exists(), f"{spec} is missing: the test container mounts the repository's specs/ at REPO_ROOT"
    return build_matrix(spec_ids(spec.read_text(encoding="utf-8")),
                        collect_test_names(BACKEND_TESTS, REPO / "prototype" / "frontend" / "src"))


def test_FR_130_SC_005_every_requirement_has_a_named_test_or_a_listed_manual_check(rows):
    missing = {r.id for r in rows if r.status == "missing"}
    assert missing == set(AWAITING), f"missing: {sorted(missing - set(AWAITING))}; covered, so drop from AWAITING: {sorted(set(AWAITING) - missing)}"


def test_FR_130_the_manual_checks_are_the_dictation_and_the_offline_demo(rows):
    assert {r.id for r in rows if r.status == "manual"} == set(MANUAL) == {"AS-4.1c", "AS-8.5", "SC-007"}
