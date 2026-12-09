"""Alert rules and scoring (spec §6, FR-010 to FR-013, plan §11): hand-worked cases for every
severity band, the urgency and exposure factors, and the tie-break order. Expected values are
worked out by hand from spec §6, not from the code."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.alerts.model import AlertType, CustomerData, Severity, Urgency
from app.alerts.rules import detect_alerts, load_rules
from app.alerts.scoring import exposure_factor, rank_customers, score_alert

AS_OF = date(2026, 12, 9)
RULES = load_rules()


def days(n: int) -> date:
    return AS_OF + timedelta(days=n)


def customer(name: str = "Al Noor Trading LLC", **data) -> CustomerData:
    return CustomerData(customer_id=uuid.uuid4(), code="C-X", trade_name=name, **data)


def overdraft(limit: int, utilised: int, expires_in: int = 200) -> dict:
    return {"kind": "overdraft", "limit_aed": Decimal(limit), "utilised_aed": Decimal(utilised), "expires_on": days(expires_in)}


def facility(kind: str, expires_in: int, limit: int = 1_000_000) -> dict:
    return {"kind": kind, "limit_aed": Decimal(limit), "utilised_aed": Decimal(0), "expires_on": days(expires_in)}


def only(alerts, alert_type: AlertType):
    return [a for a in alerts if a.alert_type == alert_type]


# ------------------------------------------------------------------ §6.1 detection


@pytest.mark.parametrize(
    ("utilised", "expected"),
    [
        (1_040_000, (Severity.HIGH, Urgency.OVERDUE)),  # 104%: breached
        (1_000_001, (Severity.HIGH, Urgency.OVERDUE)),
        (1_000_000, (Severity.MEDIUM, Urgency.NORMAL)),  # exactly 100% is not a breach
        (900_001, (Severity.MEDIUM, Urgency.NORMAL)),
        (900_000, None),  # exactly 90% raises nothing
        (500_000, None),
    ],
)
def test_FR_010_overdraft_limit_breach_bands(utilised, expected):
    alerts = only(detect_alerts(customer(facilities=[overdraft(1_000_000, utilised)]), AS_OF, RULES), AlertType.OVERDRAFT)
    assert [(a.severity, a.urgency) for a in alerts] == ([expected] if expected else [])


def test_FR_011_an_alert_records_its_figures_and_the_rule_that_raised_it():
    [alert] = detect_alerts(customer(facilities=[overdraft(750_000, 780_000)]), AS_OF, RULES)
    assert alert.figures == {"utilisation_pct": 104.0, "limit_aed": 750000.0, "utilised_aed": 780000.0}
    assert alert.rule == "overdraft_limit_breach: utilisation > 100% of limit"


@pytest.mark.parametrize(
    ("due_in", "expected"),
    [
        (-10, (Severity.HIGH, Urgency.OVERDUE)),
        (-1, (Severity.HIGH, Urgency.OVERDUE)),
        (0, (Severity.MEDIUM, Urgency.DUE_SOON)),  # due today: not yet passed
        (7, (Severity.MEDIUM, Urgency.DUE_SOON)),
        (8, (Severity.MEDIUM, Urgency.NORMAL)),
        (30, (Severity.MEDIUM, Urgency.NORMAL)),
        (31, None),
    ],
)
def test_FR_010_kyc_review_due_bands(due_in, expected):
    data = customer(kyc_reviews=[{"next_due_on": days(due_in), "last_reviewed_on": days(due_in - 365)}])
    alerts = only(detect_alerts(data, AS_OF, RULES), AlertType.KYC)
    assert [(a.severity, a.urgency) for a in alerts] == ([expected] if expected else [])
    if expected:
        assert alerts[0].figures["days_to_due"] == due_in


@pytest.mark.parametrize(
    ("expires_in", "expected"),
    [
        (-2, (Severity.HIGH, Urgency.OVERDUE)),  # already expired
        (0, (Severity.HIGH, Urgency.DUE_SOON)),
        (5, (Severity.HIGH, Urgency.DUE_SOON)),
        (12, (Severity.HIGH, Urgency.NORMAL)),
        (30, (Severity.HIGH, Urgency.NORMAL)),
        (31, (Severity.MEDIUM, Urgency.NORMAL)),
        (60, (Severity.MEDIUM, Urgency.NORMAL)),
        (61, None),
    ],
)
def test_FR_010_facility_expiry_bands(expires_in, expected):
    alerts = only(detect_alerts(customer(facilities=[facility("trade_line", expires_in)]), AS_OF, RULES), AlertType.EXPIRY)
    assert [(a.severity, a.urgency) for a in alerts] == ([expected] if expected else [])


def test_FR_010_each_expiring_facility_is_its_own_alert():
    data = customer(facilities=[facility("trade_line", 12), facility("working_capital", 45), facility("term_loan", 400)])
    alerts = only(detect_alerts(data, AS_OF, RULES), AlertType.EXPIRY)
    assert [(a.figures["facility_kind"], a.severity) for a in alerts] == [
        ("trade_line", Severity.HIGH), ("working_capital", Severity.MEDIUM),
    ]


def history(average: int, recent: list[tuple[int, int]]) -> list[dict]:
    """30 debits of `average` spread over days 3–92 before the Digest date, plus `recent` as
    (amount, days ago). Credits never count."""
    rows = [{"booked_on": days(-(3 + 3 * i)), "amount_aed": Decimal(average), "direction": "debit"} for i in range(30)]
    rows.append({"booked_on": days(-1), "amount_aed": Decimal(9_000_000), "direction": "credit"})
    rows += [{"booked_on": days(-ago), "amount_aed": Decimal(amount), "direction": "debit"} for amount, ago in recent]
    return rows


@pytest.mark.parametrize(
    ("average", "recent", "raised"),
    [
        (40_000, [(420_000, 2)], True),  # 10.5× and over AED 100k
        (40_000, [(120_001, 0)], True),  # just over 3× and over 100k, today
        (40_000, [(120_000, 1)], False),  # exactly 3×: not more than 3×
        (20_000, [(100_000, 1)], False),  # 5× but not over AED 100k
        (60_000, [(150_000, 1)], False),  # over 100k but only 2.5×
        (40_000, [(420_000, 3)], False),  # 3 days ago is outside the last 3 days
        (40_000, [], False),
    ],
)
def test_FR_010_unusual_payment_needs_both_three_times_the_average_and_aed_100k(average, recent, raised):
    alerts = only(detect_alerts(customer(payments=history(average, recent)), AS_OF, RULES), AlertType.PAYMENT)
    assert len(alerts) == (1 if raised else 0)
    if raised:
        assert (alerts[0].severity, alerts[0].urgency) == (Severity.MEDIUM, Urgency.NORMAL)
        assert alerts[0].figures["average_payment_aed"] == float(average)


@pytest.mark.parametrize(
    ("tone", "ago", "expected"),
    [
        ("adverse", 0, Severity.HIGH),
        ("adverse", 6, Severity.HIGH),
        ("adverse", 7, None),  # the last 7 days are today and the 6 before
        ("neutral", 3, Severity.LOW),
        ("positive", 4, Severity.LOW),
    ],
)
def test_FR_010_customer_news_in_the_last_7_days(tone, ago, expected):
    data = customer(news=[{"published_on": days(-ago), "tone": tone, "headline": "Headline"}])
    alerts = only(detect_alerts(data, AS_OF, RULES), AlertType.NEWS)
    assert [a.severity for a in alerts] == ([expected] if expected else [])


def test_FR_010_a_customer_with_nothing_due_has_no_alerts():
    data = customer(
        facilities=[overdraft(500_000, 250_000), facility("term_loan", 300)],
        kyc_reviews=[{"next_due_on": days(120), "last_reviewed_on": days(-245)}],
        payments=history(30_000, [(40_000, 1)]),
        news=[{"published_on": days(-20), "tone": "adverse", "headline": "Old"}],
    )
    assert detect_alerts(data, AS_OF, RULES) == []


# ------------------------------------------------------------------ §6.2 scoring


@pytest.mark.parametrize(
    ("limits_aed", "expected"),
    [
        ([], 1.0),  # no Facilities: 1 + log10(1)
        ([9_000_000], 2.0),  # 1 + log10(1 + 9)
        ([4_000_000, 5_000_000], 2.0),  # total of all limits
        ([99_000_000], 3.0),
        ([1_000_000], 1.30103),  # 1 + log10(2)
    ],
)
def test_FR_012_exposure_factor(limits_aed, expected):
    assert exposure_factor([Decimal(x) for x in limits_aed]) == pytest.approx(expected, abs=1e-5)


@pytest.mark.parametrize(
    ("severity", "urgency", "exposure", "expected"),
    [
        (Severity.HIGH, Urgency.OVERDUE, 2.0, 9.0),  # 3 × 1.5 × 2
        (Severity.HIGH, Urgency.DUE_SOON, 2.0, 7.2),  # 3 × 1.2 × 2
        (Severity.MEDIUM, Urgency.NORMAL, 2.0, 4.0),  # 2 × 1.0 × 2
        (Severity.LOW, Urgency.NORMAL, 1.0, 1.0),
        (Severity.MEDIUM, Urgency.DUE_SOON, 1.30103, 3.12247),  # 2 × 1.2 × 1.30103
    ],
)
def test_FR_012_alert_score_is_severity_times_urgency_times_exposure(severity, urgency, exposure, expected):
    [alert] = detect_alerts(customer(facilities=[overdraft(1_000_000, 1_040_000)]), AS_OF, RULES)
    alert = alert.model_copy(update={"severity": severity, "urgency": urgency})
    assert score_alert(alert, exposure, RULES).score == pytest.approx(expected, abs=1e-5)


def test_FR_013_priority_is_the_sum_of_alert_scores_highest_first():
    # A: overdraft 104% on a AED 9m exposure (overdraft 1m + term loan 8m):
    #    High × breached × 2.0 = 9.0, plus KYC due in 20 days: Medium × 1.0 × 2.0 = 4.0 → 13.0.
    a = customer("Alpha", facilities=[overdraft(1_000_000, 1_040_000), facility("term_loan", 900, 8_000_000)],
                 kyc_reviews=[{"next_due_on": days(20), "last_reviewed_on": days(-345)}])
    # B: adverse news, no Facilities: High × 1.0 × 1.0 = 3.0.
    b = customer("Beta", news=[{"published_on": days(-1), "tone": "adverse", "headline": "Fine"}])
    # C: nothing → not ranked.
    c = customer("Gamma", facilities=[overdraft(500_000, 100_000)])

    ranked = rank_customers([(d, detect_alerts(d, AS_OF, RULES)) for d in (b, c, a)], RULES)

    assert [(r.trade_name, r.priority_score) for r in ranked] == [("Alpha", 13.0), ("Beta", 3.0)]
    assert [s.score for s in ranked[0].alerts] == [9.0, 4.0]  # highest-scoring Alert first


def test_FR_013_ties_break_by_highest_single_severity_then_customer_name():
    # All three score 3.0 with no Facilities (exposure 1.0). Zeta has one High (3); Delta and
    # Alpha each have a Medium KYC Review due in 20+ days (2) and a Low neutral news item (1).
    adverse = {"published_on": days(-1), "tone": "adverse", "headline": "x"}
    neutral = {"published_on": days(-1), "tone": "neutral", "headline": "y"}
    zeta = customer("Zeta", news=[adverse])
    delta = customer("Delta", news=[neutral], kyc_reviews=[{"next_due_on": days(20), "last_reviewed_on": days(-345)}])
    alpha = customer("Alpha", news=[neutral], kyc_reviews=[{"next_due_on": days(25), "last_reviewed_on": days(-340)}])

    ranked = rank_customers([(d, detect_alerts(d, AS_OF, RULES)) for d in (alpha, delta, zeta)], RULES)

    assert [(r.trade_name, r.priority_score) for r in ranked] == [("Zeta", 3.0), ("Alpha", 3.0), ("Delta", 3.0)]


def test_FR_012_weights_and_thresholds_are_configuration():
    assert RULES.scoring.severity_weights == {Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1}
    assert RULES.scoring.urgency_factors == {Urgency.OVERDUE: 1.5, Urgency.DUE_SOON: 1.2, Urgency.NORMAL: 1.0}
    assert RULES.unusual_payment.min_amount_aed == 100_000
