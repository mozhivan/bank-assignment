"""Ticket 42: "today" is the business date in Dubai, not the UTC date (FR-010, FR-030)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.clock import business_today
from app.config import Settings


@pytest.mark.parametrize(
    ("utc", "expected"),
    [
        (datetime(2026, 12, 9, 19, 59, tzinfo=UTC), date(2026, 12, 9)),  # 23:59 in Dubai
        (datetime(2026, 12, 9, 20, 0, tzinfo=UTC), date(2026, 12, 10)),  # midnight in Dubai
        (datetime(2026, 12, 9, 21, 0, tzinfo=UTC), date(2026, 12, 10)),  # 01:00 in Dubai
    ],
)
def test_FR_010_the_business_date_is_the_date_in_dubai(utc, expected):
    assert business_today(Settings(), now=utc) == expected


def test_FR_010_the_business_time_zone_is_a_setting():
    assert business_today(Settings(business_timezone="UTC"), now=datetime(2026, 12, 9, 21, 0, tzinfo=UTC)) == date(2026, 12, 9)
