"""What the alert engine works with (spec §6, FR-011): the data one Customer's rules read, and the
Alerts they raise."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


class AlertType(StrEnum):
    OVERDRAFT = "Overdraft Limit Breach"
    KYC = "KYC Review Due"
    EXPIRY = "Facility Expiry"
    PAYMENT = "Unusual Payment"
    NEWS = "Customer News"


class Severity(StrEnum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Urgency(StrEnum):
    """Which urgency factor applies (spec §6.2): overdue or already breached, due within a week,
    or neither."""

    OVERDUE = "overdue"
    DUE_SOON = "due_soon"
    NORMAL = "normal"


class Alert(BaseModel):
    """One signal about one Customer, with exactly one Alert Type (FR-011)."""

    model_config = ConfigDict(frozen=True)

    customer_id: uuid.UUID
    alert_type: AlertType
    severity: Severity
    urgency: Urgency
    figures: dict[str, Any]  # what triggered it, such as utilisation_pct or days_to_expiry
    rule: str  # which rule and band raised it


@dataclass(frozen=True)
class CustomerData:
    """Everything the rules read for one Customer, as the adapters return it (rows as mappings
    with the adapters' field names). Loaded once per Digest build."""

    customer_id: uuid.UUID
    code: str
    trade_name: str
    facilities: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    kyc_reviews: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    payments: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    news: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
