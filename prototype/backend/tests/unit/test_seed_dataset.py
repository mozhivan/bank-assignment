"""The synthetic data set (spec §7.1, plan §5.12): fixed IDs, dates relative to the seed day,
and the Alert distribution the demo needs. Built in memory; no database involved."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal

import pytest
from argon2 import PasswordHasher

from app.config import get_settings
from seed.generators import build_dataset
from seed.identities import IDENTITIES
from seed.ids import uuid_for
from tests.spec_reference import reference_alerts

SEED_DAY = date(2026, 12, 9)


@pytest.fixture(scope="module")
def dataset():
    return build_dataset(SEED_DAY)


def test_FR_100_same_seed_day_gives_identical_data(dataset):
    again = build_dataset(SEED_DAY)
    for database in ("crm", "core_banking"):
        assert getattr(again, database) == getattr(dataset, database)
    strip = lambda rows: [{k: v for k, v in r.items() if k != "password_hash"} for r in rows]  # noqa: E731
    assert strip(again.assistant["users"]) == strip(dataset.assistant["users"])


def test_FR_105_ids_come_from_business_keys_and_survive_a_new_seed_day(dataset):
    later = build_dataset(SEED_DAY + timedelta(days=30))
    for database in ("crm", "core_banking"):
        for table, rows in getattr(dataset, database).items():
            assert [r["id"] for r in rows] == [r["id"] for r in getattr(later, database)[table]], table
    first = dataset.crm["customers"][0]
    assert first["id"] == uuid_for("customer", first["code"])


def test_FR_101_dates_move_with_the_seed_day(dataset):
    later = build_dataset(SEED_DAY + timedelta(days=30))
    for before, after in zip(dataset.core_banking["kyc_reviews"], later.core_banking["kyc_reviews"], strict=True):
        assert after["next_due_on"] - before["next_due_on"] == timedelta(days=30)
    assert reference_alerts(later, SEED_DAY + timedelta(days=30)) == reference_alerts(dataset, SEED_DAY)


def test_FR_101_seed_day_alert_distribution_matches_spec_7_1(dataset):
    alerts = reference_alerts(dataset, SEED_DAY)
    per_type = Counter(alert_type for found in alerts.values() for alert_type, _ in found)
    assert set(per_type) == {
        "Overdraft Limit Breach", "KYC Review Due", "Facility Expiry", "Unusual Payment", "Customer News",
    }
    assert min(per_type.values()) >= 2, per_type  # every Alert Type at least twice
    assert any(len(found) >= 2 for found in alerts.values())  # a Customer with 2+ Alerts

    rm_of = {c["code"]: c["rm_id"] for c in dataset.crm["customers"]}
    for rm in dataset.crm["relationship_managers"]:
        portfolio = [code for code, rm_id in rm_of.items() if rm_id == rm["id"]]
        assert 10 <= len(portfolio) <= 14  # about 12 per RM
        assert sum(1 for code in portfolio if not alerts.get(code)) >= 3
        # Every Alert Type shows for at least one RM on the seed day (FR-101).
    rm_types = defaultdict(set)
    for code, found in alerts.items():
        rm_types[rm_of[code]].update(t for t, _ in found)
    assert set().union(*rm_types.values()) == set(per_type)


def test_FR_103_at_least_120_days_of_transactions_per_customer(dataset):
    owner = {a["id"]: a["customer_id"] for a in dataset.core_banking["accounts"]}
    first_day: dict = {}
    for t in dataset.core_banking["transactions"]:
        customer = owner[t["account_id"]]
        first_day[customer] = min(first_day.get(customer, t["booked_on"]), t["booked_on"])
    assert len(first_day) == len(dataset.crm["customers"])
    assert all((SEED_DAY - d).days >= 120 for d in first_day.values())


def test_FR_100_contacts_history_and_identities(dataset):
    crm = dataset.crm
    per_customer = Counter(c["customer_id"] for c in crm["contacts"])
    assert all(1 <= per_customer[c["id"]] <= 3 for c in crm["customers"])
    assert crm["call_reports"] and crm["follow_up_tasks"]
    assert all(r["batch_id"] is None for r in crm["call_reports"])  # history, not approved Drafts
    assert {u["username"] for u in dataset.assistant["users"]} == {i.username for i in IDENTITIES.values()}
    assert {r["username"] for r in crm["relationship_managers"]} == {
        i.username for i in IDENTITIES.values() if i.role == "rm"
    }


def test_FR_001_demo_password_is_stored_only_as_a_salted_argon2_hash(dataset):
    hashes = [u["password_hash"] for u in dataset.assistant["users"]]
    assert all(h.startswith("$argon2id$") for h in hashes)
    assert len(set(hashes)) == len(hashes)  # salted: no two alike
    assert all(PasswordHasher().verify(h, get_settings().demo_password) for h in hashes)


def test_exposure_is_positive_for_every_scenario_customer(dataset):
    # The scoring's exposure factor (spec §6.2) needs a Facility limit for every Customer.
    limits = defaultdict(Decimal)
    for f in dataset.core_banking["facilities"]:
        limits[f["customer_id"]] += f["limit_aed"]
    assert all(limits[c["id"]] > 0 for c in dataset.crm["customers"])
    assert all(math.isfinite(float(v)) for v in limits.values())


def test_FR_100_contact_email_domains_keep_the_whole_trade_name(dataset):
    """Ticket 44: a domain is the whole trade name, never cut mid-word."""
    customers = {c["id"]: c for c in dataset.crm["customers"]}
    for contact in dataset.crm["contacts"]:
        domain = contact["email"].split("@")[1].removesuffix(".example")
        last_word = "".join(ch for ch in customers[contact["customer_id"]]["trade_name"].split()[-1].lower() if ch.isalnum())
        assert domain.endswith(last_word), (contact["email"], customers[contact["customer_id"]]["trade_name"])
    gulf_pearl = next(c for c in dataset.crm["customers"] if c["trade_name"] == "Gulf Pearl Foodstuff Trading")
    assert {c["email"].split("@")[1] for c in dataset.crm["contacts"] if c["customer_id"] == gulf_pearl["id"]} == {
        "gulfpearlfoodstufftrading.example"
    }
