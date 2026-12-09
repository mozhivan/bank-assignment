"""Alert detection (spec §6.1, FR-010, FR-011, ADR-0001): one pure rule per Alert Type, from a
Customer's data and the Digest date to its Alerts. Thresholds come from `rules.yaml`. No model is
involved, so the same data and day always give the same Alerts (NFR-002, AS-2.4)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.alerts.model import Alert, AlertType, CustomerData, Severity, Urgency

RULES_FILE = Path(__file__).with_name("rules.yaml")


class OverdraftRule(BaseModel):
    high_above: Decimal
    medium_above: Decimal


class KycRule(BaseModel):
    medium_within_days: int


class ExpiryRule(BaseModel):
    high_within_days: int
    medium_within_days: int


class PaymentRule(BaseModel):
    recent_days: int
    baseline_days: int
    multiple_of_average: Decimal
    min_amount_aed: Decimal


class NewsRule(BaseModel):
    recent_days: int
    severity_by_tone: dict[str, Severity]


class Scoring(BaseModel):
    severity_weights: dict[Severity, int]
    urgency_factors: dict[Urgency, float]
    due_soon_days: int


class Rules(BaseModel):
    overdraft_limit_breach: OverdraftRule
    kyc_review_due: KycRule
    facility_expiry: ExpiryRule
    unusual_payment: PaymentRule
    customer_news: NewsRule
    scoring: Scoring


@cache
def load_rules(path: Path = RULES_FILE) -> Rules:
    return Rules.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _due_urgency(days_left: int, rules: Rules) -> Urgency:
    if days_left < 0:
        return Urgency.OVERDUE
    return Urgency.DUE_SOON if days_left <= rules.scoring.due_soon_days else Urgency.NORMAL


def _pct(value: Decimal) -> str:
    return f"{value * 100:.0f}%"


def overdraft_limit_breach(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    rule = rules.overdraft_limit_breach
    alerts = []
    for f in data.facilities:
        if f["kind"] != "overdraft" or not f["limit_aed"]:
            continue
        used = Decimal(f["utilised_aed"]) / Decimal(f["limit_aed"])
        if used > rule.high_above:
            severity, urgency = Severity.HIGH, Urgency.OVERDUE  # already breached
            text = f"utilisation > {_pct(rule.high_above)} of limit"
        elif used > rule.medium_above:
            severity, urgency = Severity.MEDIUM, Urgency.NORMAL
            text = f"utilisation > {_pct(rule.medium_above)} and ≤ {_pct(rule.high_above)} of limit"
        else:
            continue
        alerts.append(Alert(
            customer_id=data.customer_id, alert_type=AlertType.OVERDRAFT, severity=severity, urgency=urgency,
            figures={
                "utilisation_pct": round(float(used * 100), 1),
                "limit_aed": float(f["limit_aed"]),
                "utilised_aed": float(f["utilised_aed"]),
            },
            rule=f"overdraft_limit_breach: {text}",
        ))
    return alerts


def kyc_review_due(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    rule = rules.kyc_review_due
    alerts = []
    for k in data.kyc_reviews:
        days_left = (k["next_due_on"] - as_of).days
        if days_left < 0:
            severity, text = Severity.HIGH, "review date has passed"
        elif days_left <= rule.medium_within_days:
            severity, text = Severity.MEDIUM, f"due within {rule.medium_within_days} days"
        else:
            continue
        alerts.append(Alert(
            customer_id=data.customer_id, alert_type=AlertType.KYC, severity=severity,
            urgency=_due_urgency(days_left, rules),
            figures={"days_to_due": days_left, "due_on": k["next_due_on"].isoformat()},
            rule=f"kyc_review_due: {text}",
        ))
    return alerts


def facility_expiry(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    rule = rules.facility_expiry
    alerts = []
    for f in sorted(data.facilities, key=lambda f: f["expires_on"]):
        days_left = (f["expires_on"] - as_of).days
        if days_left <= rule.high_within_days:  # an expired Facility counts too, as overdue
            severity = Severity.HIGH
            text = "has expired" if days_left < 0 else f"expires within {rule.high_within_days} days"
        elif days_left <= rule.medium_within_days:
            severity = Severity.MEDIUM
            text = f"expires within {rule.high_within_days + 1}–{rule.medium_within_days} days"
        else:
            continue
        alerts.append(Alert(
            customer_id=data.customer_id, alert_type=AlertType.EXPIRY, severity=severity,
            urgency=_due_urgency(days_left, rules),
            figures={
                "facility_kind": f["kind"],
                "days_to_expiry": days_left,
                "expires_on": f["expires_on"].isoformat(),
                "limit_aed": float(f["limit_aed"]),
            },
            rule=f"facility_expiry: {text}",
        ))
    return alerts


def unusual_payment(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    """The largest payment out in the recent window, if it is over the multiple of the average
    payment out in the baseline window before it and over the minimum amount."""
    rule = rules.unusual_payment
    debits = [p for p in data.payments if p["direction"] == "debit"]
    age = lambda p: (as_of - p["booked_on"]).days  # noqa: E731
    recent = [p for p in debits if 0 <= age(p) < rule.recent_days]
    baseline = [Decimal(p["amount_aed"]) for p in debits if rule.recent_days <= age(p) < rule.recent_days + rule.baseline_days]
    if not recent or not baseline:
        return []
    average = sum(baseline) / len(baseline)
    largest = max(recent, key=lambda p: (Decimal(p["amount_aed"]), p["booked_on"]))
    amount = Decimal(largest["amount_aed"])
    if not (amount > rule.multiple_of_average * average and amount > rule.min_amount_aed):
        return []
    return [Alert(
        customer_id=data.customer_id, alert_type=AlertType.PAYMENT, severity=Severity.MEDIUM, urgency=Urgency.NORMAL,
        figures={
            "amount_aed": float(amount),
            "average_payment_aed": round(float(average), 2),
            "multiple_of_average": round(float(amount / average), 1),
            "days_ago": age(largest),
            **({"counterparty": largest["counterparty"]} if largest.get("counterparty") else {}),
        },
        rule=(
            f"unusual_payment: > {rule.multiple_of_average}× the {rule.baseline_days}-day average payment and "
            f"> AED {rule.min_amount_aed:,.0f}, in the last {rule.recent_days} days"
        ),
    )]


def customer_news(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    rule = rules.customer_news
    alerts = []
    for n in sorted(data.news, key=lambda n: n["published_on"], reverse=True):
        days_ago = (as_of - n["published_on"]).days
        if not 0 <= days_ago < rule.recent_days or n["tone"] not in rule.severity_by_tone:
            continue
        alerts.append(Alert(
            customer_id=data.customer_id, alert_type=AlertType.NEWS, severity=rule.severity_by_tone[n["tone"]],
            urgency=Urgency.NORMAL,
            figures={"tone": n["tone"], "days_ago": days_ago, "headline": n["headline"]},
            rule=f"customer_news: {n['tone']} news in the last {rule.recent_days} days",
        ))
    return alerts


RULE_FUNCTIONS: tuple[Callable[[CustomerData, date, Rules], list[Alert]], ...] = (
    overdraft_limit_breach, kyc_review_due, facility_expiry, unusual_payment, customer_news,
)


def detect_alerts(data: CustomerData, as_of: date, rules: Rules) -> list[Alert]:
    """Every Alert for one Customer as of the Digest date, in rule order."""
    return [alert for rule in RULE_FUNCTIONS for alert in rule(data, as_of, rules)]
