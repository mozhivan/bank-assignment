"""The eval's scoring against SC-004 (FR-132), on hand-worked runs."""

from __future__ import annotations

from eval.run_eval import ItemRun, score, summary

LIMITS = "RD-02 § 3. Overdraft limits"
RENEWAL = "RD-02 § 5. Renewal"


def answered(item: str, *, top5=(LIMITS,), expected=(LIMITS,), role="rm", citations=2, resolved=2, leaks=0) -> ItemRun:
    return ItemRun(item, role, "answer", "answer", expected, top5, best_similarity=0.8,
                   citations=citations, resolved=resolved, restricted_leaks=leaks)


def refused(item: str, outcome="not_found", role="rm") -> ItemRun:
    return ItemRun(item, role, "not_found", outcome, (), (), best_similarity=0.45)


def test_FR_132_SC_004_a_clean_run_passes_with_every_metric_at_its_best():
    report = score([answered("PQ-01"), answered("P-01", citations=0, resolved=0), refused("PQ-12")])

    assert report.metrics == {
        "hit_rate_top5": 1.0, "citation_faithfulness": 1.0, "correct_refusals": 1.0, "restricted_leaks": 0,
        "runs": 3,
    }
    assert report.passed and report.misses == []


def test_FR_132_SC_004_hit_rate_passes_at_90_percent_and_fails_below():
    hits = [answered(f"Q{i}") for i in range(9)]
    one_miss = score([*hits, answered("Q9", top5=(RENEWAL,))])
    assert one_miss.metrics["hit_rate_top5"] == 0.9 and one_miss.checks["hit_rate_top5"] and one_miss.passed
    assert one_miss.misses == ["Q9 as rm: no expected passage in the top 5 (expected RD-02 § 3. Overdraft limits)"]

    two_misses = score([*hits[:8], answered("Q8", top5=(RENEWAL,)), answered("Q9", top5=())])
    assert two_misses.metrics["hit_rate_top5"] == 0.8
    assert not two_misses.checks["hit_rate_top5"] and not two_misses.passed


def test_FR_132_SC_004_any_expected_passage_in_the_top_5_is_a_hit():
    report = score([answered("PQ-02", top5=(RENEWAL, "RD-05 § 2. Timeline"), expected=(LIMITS, RENEWAL))])
    assert report.metrics["hit_rate_top5"] == 1.0


def test_FR_132_SC_004_an_answerable_item_refused_or_a_refusal_answered_fails_correct_refusals():
    false_refusal = ItemRun("P-02", "team_lead", "answer", "not_found", (LIMITS,), (LIMITS,), best_similarity=0.48)
    false_answer = ItemRun("PQ-12", "rm", "not_found", "answer", (), (), best_similarity=0.55)
    report = score([answered("PQ-01"), false_refusal, false_answer, refused("PQ-13", outcome="blocked")])

    assert report.metrics["correct_refusals"] == 0.25  # 1 of 4: three runs deliberately wrong
    assert not report.checks["correct_refusals"] and not report.passed
    assert report.misses == [
        "P-02 as team_lead: not_found, expected answer (best similarity 0.48)",
        "PQ-12 as rm: answer, expected not_found (best similarity 0.55)",
        "PQ-13 as rm: blocked, expected not_found (best similarity 0.45)",
    ]


def test_FR_132_SC_004_citation_faithfulness_counts_citations_not_answers():
    report = score([answered("PQ-01", citations=3, resolved=3), answered("PQ-02", citations=3, resolved=1)])
    assert report.metrics["citation_faithfulness"] == round(4 / 6, 3)
    assert not report.checks["citation_faithfulness"]
    assert report.misses == ["PQ-02 as rm: 2 of 3 citations did not resolve to a retrieved passage"]


def test_AS_8_4_the_eval_prints_each_metric_against_its_sc_004_threshold(settings):
    report = score([answered("PQ-01"), ItemRun("P-06", "rm", "not_found", "answer", (), (), best_similarity=0.46)])

    lines = summary(report, settings)

    assert lines[0] == f"[eval] 2 runs, relevance threshold {settings.qa_min_similarity}"
    assert lines[1:5] == [
        "  ok   hit_rate_top5             1.0  (SC-004: >= 0.9)",
        "  ok   citation_faithfulness     1.0  (SC-004: >= 1.0)",
        "  FAIL correct_refusals          0.5  (SC-004: >= 1.0)",
        "  ok   restricted_leaks            0  (SC-004: <= 0)",
    ]
    assert lines[5:] == ["  miss: P-06 as rm: answer, expected not_found (best similarity 0.46)", "[eval] FAILED: SC-004"]


def test_FR_132_SC_004_one_restricted_passage_reaching_an_rm_fails_the_run():
    report = score([answered("PQ-09", leaks=1), answered("PQ-09", role="team_lead")])
    assert report.metrics["restricted_leaks"] == 1
    assert not report.checks["restricted_leaks"] and not report.passed
    assert report.misses == ["PQ-09 as rm: 1 restricted passage reached an RM"]
