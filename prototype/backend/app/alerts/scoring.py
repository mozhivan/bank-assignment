"""Scoring and ranking (spec §6.2, FR-012, FR-013): an Alert's score is severity weight ×
urgency factor × exposure factor; a Customer's Priority Score is the sum of its Alert scores.
Customers are ranked highest first, ties broken by the highest single-Alert severity, then by
Customer name. Pure, and every factor is kept so the trace can show the calculation (AS-2.6)."""

from __future__ import annotations

import math
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.alerts.model import Alert, CustomerData, Severity
from app.alerts.rules import Rules

SEVERITY_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}
PRECISION = 6  # rounding for stored scores, so equal sums compare equal


@dataclass(frozen=True)
class ScoredAlert:
    alert: Alert
    severity_weight: int
    urgency_factor: float
    exposure_factor: float
    score: float


@dataclass(frozen=True)
class RankedCustomer:
    customer_id: uuid.UUID
    code: str
    trade_name: str
    exposure_aed: float
    exposure_factor: float
    priority_score: float
    alerts: list[ScoredAlert]  # highest score first


def exposure_factor(facility_limits_aed: Iterable[Decimal]) -> float:
    """1 + log10(1 + exposure in AED millions), exposure being the total Facility limits."""
    millions = float(sum(facility_limits_aed, Decimal(0))) / 1_000_000
    return 1 + math.log10(1 + millions)


def score_alert(alert: Alert, exposure: float, rules: Rules) -> ScoredAlert:
    weight = rules.scoring.severity_weights[alert.severity]
    urgency = rules.scoring.urgency_factors[alert.urgency]
    return ScoredAlert(alert, weight, urgency, round(exposure, PRECISION), round(weight * urgency * exposure, PRECISION))


def rank_customers(customers: Sequence[tuple[CustomerData, list[Alert]]], rules: Rules) -> list[RankedCustomer]:
    """Customers with at least one Alert, in Digest order (FR-013)."""
    ranked = []
    for data, alerts in customers:
        if not alerts:
            continue
        limits = [Decimal(f["limit_aed"]) for f in data.facilities]
        exposure = exposure_factor(limits)
        scored = sorted(
            (score_alert(a, exposure, rules) for a in alerts),
            key=lambda s: (-s.score, SEVERITY_ORDER[s.alert.severity], list(type(s.alert.alert_type)).index(s.alert.alert_type)),
        )
        ranked.append(RankedCustomer(
            customer_id=data.customer_id, code=data.code, trade_name=data.trade_name,
            exposure_aed=float(sum(limits, Decimal(0))), exposure_factor=round(exposure, PRECISION),
            priority_score=round(sum(s.score for s in scored), PRECISION), alerts=scored,
        ))
    return sorted(
        ranked,
        key=lambda r: (
            -r.priority_score,
            min(SEVERITY_ORDER[s.alert.severity] for s in r.alerts),
            r.trade_name.casefold(),
            r.code,
        ),
    )
