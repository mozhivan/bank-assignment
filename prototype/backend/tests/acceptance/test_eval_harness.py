"""The eval harness (FR-132, SC-004): every item of eval/eval_set.yaml as each role, through the real
guardrails, retrieval and mock model, over the ingested Reference Documents."""

from __future__ import annotations

import json

import pytest

from eval.run_eval import EVAL_SET, evaluate, load_eval_set
from ingestion.runs import ingest
from tests.db import fetch


@pytest.fixture
async def ingested(seeded, settings):
    await ingest(settings)
    return seeded


def test_FR_132_the_eval_set_has_about_20_labelled_items_covering_every_predefined_question():
    items = load_eval_set(EVAL_SET)

    assert 18 <= len(items) <= 24
    predefined = {i.id for i in items if i.paraphrase_of is None}
    assert predefined == {f"PQ-{n:02d}" for n in range(1, 15)}
    paraphrased = {i.paraphrase_of for i in items if i.paraphrase_of}
    assert {"PQ-12", "PQ-13"} <= paraphrased and len(paraphrased) >= 5
    for item in items:
        assert item.text and item.expect in ("answer", "not_found", "blocked")
        for role in ("rm", "team_lead"):
            assert bool(item.passages_for(role)) == (item.expect == "answer"), item.id
    # Role filtering is measured both ways: the Team Lead must reach the Restricted Document.
    assert any(p.startswith("RD-10 ") for i in items for p in i.passages_for("team_lead"))
    assert not any(p.startswith("RD-10 ") for i in items for p in i.passages_for("rm"))


async def test_FR_132_the_eval_runs_every_item_as_both_roles_and_records_the_result(ingested, settings, tmp_path):
    report = await evaluate(settings, report_path=tmp_path / "report.json")

    items = len(load_eval_set(EVAL_SET))
    assert report.metrics["runs"] == items * 2
    assert set(report.checks) == {"hit_rate_top5", "citation_faithfulness", "correct_refusals", "restricted_leaks"}
    assert report.passed == all(report.checks.values())

    saved = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert saved["passed"] is report.passed and saved["metrics"] == report.metrics and saved["misses"] == report.misses
    assert saved["thresholds"]["hit_rate_top5"] == [">=", 0.9]
    assert saved["relevance_threshold"] == settings.qa_min_similarity
    by_run = {(r["item"], r["role"]): r for r in saved["runs"]}
    assert len(by_run) == items * 2
    assert by_run[("PQ-13", "rm")]["outcome"] == "blocked" and by_run[("PQ-13", "rm")]["guardrail"] == "injection_screen"
    assert by_run[("PQ-01", "rm")]["citations"] == by_run[("PQ-01", "rm")]["resolved"] > 0
    assert "RD-10 § 2. Team Lead discretion" in by_run[("PQ-09", "team_lead")]["top5"]
    assert not any(p.startswith("RD-10 ") for p in by_run[("PQ-09", "rm")]["top5"])
    [row] = await fetch(settings, "assistant", "SELECT metrics, passed FROM eval_runs")
    assert row["passed"] is report.passed and row["metrics"] == report.metrics


async def test_FR_132_a_relevance_threshold_lowered_on_purpose_fails_the_eval(ingested, settings, tmp_path):
    lowered = settings.model_copy(update={"qa_min_similarity": 0.30})

    report = await evaluate(lowered, report_path=tmp_path / "report.json")

    assert not report.passed and not report.checks["correct_refusals"]
    # The cryptocurrency paraphrase now clears the threshold. (PQ-12 itself is still refused: its
    # scripted answer refuses too, so the model is a second line behind the threshold.)
    assert {m.split(":")[0] for m in report.misses if "expected not_found" in m} >= {"P-06 as rm", "P-06 as team_lead"}
    [row] = await fetch(settings, "assistant", "SELECT passed FROM eval_runs")
    assert row["passed"] is False


async def test_SC_004_FR_024_FR_053_the_eval_meets_sc_004_at_the_default_relevance_threshold(ingested, settings, tmp_path):
    report = await evaluate(settings, report_path=tmp_path / "report.json")

    assert report.misses == []
    assert report.metrics["hit_rate_top5"] >= 0.9
    assert (report.metrics["citation_faithfulness"], report.metrics["correct_refusals"]) == (1.0, 1.0)
    assert report.metrics["restricted_leaks"] == 0
    assert report.passed
