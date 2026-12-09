"""`make timings` (NFR-003, NFR-004, plan §12): measured and reported against the targets, never
tuned. The measuring needs the running stack; what is tested here is the arithmetic and the report,
from scripts/dev.py (mounted at REPO_ROOT in the test container)."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ["REPO_ROOT"]) if "REPO_ROOT" in os.environ else Path(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def dev():
    spec = importlib.util.spec_from_file_location("dev", REPO / "scripts" / "dev.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["dev"] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


def test_percentiles_are_nearest_rank(dev):
    ten = [0.9, 0.1, 0.5, 0.3, 0.7, 0.2, 1.0, 0.4, 0.8, 0.6]
    assert dev.percentile(ten, 50) == 0.5  # the 5th of 10
    assert dev.percentile(ten, 95) == 1.0  # the 10th: with 10 calls, p95 is the slowest
    assert dev.percentile([2.0], 95) == 2.0


def test_NFR_003_NFR_004_each_timing_is_reported_against_its_target_and_judged_on_p95(dev):
    lines = dev.timings_report([
        dev.Measure("Warm up", [68.25], dev.TARGETS["warm_up"]),
        dev.Measure("Digest", [0.04, 0.05, 0.06, 0.05, 0.07, 0.05, 0.04, 0.05, 0.06, 0.09], dev.TARGETS["digest"]),
        dev.Measure("Q&A first token", [1.8, 1.9, 2.1, 1.85, 1.9, 1.95, 1.9, 1.88, 1.92, 2.0], dev.TARGETS["qa_first_token"]),
        dev.Measure("Follow-up Drafts", [], dev.TARGETS["drafts"], note="not measured"),
        dev.Measure("Digest, first build", [3.456], None),
    ])

    assert lines == [
        "  Warm up              68.2 s                    target <= 120 s   ok",
        "  Digest               p50 0.05 s   p95 0.09 s   target <= 2 s     ok",
        "  Q&A first token      p50 1.90 s   p95 2.10 s   target <= 1.5 s   MISS",
        "  Follow-up Drafts     not measured              target <= 3 s",
        "  Digest, first build  3.46 s                    no target",
    ]


def test_NFR_003_NFR_004_the_targets_are_the_specs(dev):
    # NFR-004: cold start <= 15 minutes, warm <= 2; NFR-003: Digest 2 s, Q&A first token 1.5 s, Drafts 3 s.
    assert dev.TARGETS == {"cold_up": 900, "warm_up": 120, "digest": 2.0, "qa_first_token": 1.5, "drafts": 3.0}
