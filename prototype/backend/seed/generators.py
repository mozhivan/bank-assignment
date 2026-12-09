"""Builds the synthetic data set in memory (FR-100, FR-101, FR-103, spec §7.1, plan §5.12).

`build_dataset(seed_day)` is a pure function of the seed day (and the demo password): the same
day gives the same rows, IDs come from business keys, and every date is `seed_day + offset`.
Randomness comes from generators seeded per Customer, so adding a Customer doesn't reshuffle
the others. Only the argon2 password hashes differ between runs, because each has its own salt.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from argon2 import PasswordHasher
from faker import Faker

from app.config import get_settings
from seed.identities import IDENTITIES, Identity
from seed.ids import uuid_for
from seed.scenarios import SCENARIOS, ExtraFacility, News, Scenario

DATASET_VERSION = "2026.12-1"
HISTORY_DAYS = 120  # FR-103: the Unusual Payment rule needs a 90-day baseline
TEAM_KEY = "sme-team-dubai-1"
FILLERS_PER_RM = 5

Row = dict[str, Any]


@dataclass
class Dataset:
    seed_day: date
    crm: dict[str, list[Row]] = field(default_factory=dict)
    core_banking: dict[str, list[Row]] = field(default_factory=dict)
    assistant: dict[str, list[Row]] = field(default_factory=dict)


def _aed(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _rng(*parts: str) -> random.Random:
    # String seeds are hashed with SHA-512 by `random`, so they don't depend on PYTHONHASHSEED.
    return random.Random(":".join((DATASET_VERSION, *parts)))


# ------------------------------------------------------------------ filler Customers

_FILLER_NAMES = (
    "Al Rashid", "Golden Sands", "Silver Dune", "Najma", "Al Wasl", "Corniche", "Hatta Valley",
    "Al Qusais", "Mirdif", "Saadiyat", "Al Barsha", "Creekside",
)
_FILLER_TRADES = (
    ("General Trading", "General trading"), ("Electrical Contracting", "Electrical contracting"),
    ("Textiles", "Textile wholesale"), ("IT Solutions", "IT services"), ("Catering Services", "Catering"),
    ("Furniture Trading", "Furniture retail"), ("Travel and Tourism", "Travel agency"),
    ("Pharmacy", "Retail pharmacy"), ("Packaging Industries", "Packaging manufacturing"),
    ("Car Rental", "Vehicle rental"),
)
_EMIRATES = ("Dubai", "Dubai", "Dubai", "Sharjah", "Abu Dhabi", "Ajman")


def filler_scenarios() -> list[Scenario]:
    """Customers with no Alerts on the seed day: utilisation under 75%, KYC Reviews and expiries
    months away, ordinary payments, and only old news."""
    fillers: list[Scenario] = []
    rng = _rng("fillers")
    names = list(_FILLER_NAMES)
    trades = list(_FILLER_TRADES)
    rng.shuffle(names)
    rng.shuffle(trades)
    for n, (rm_number, rm_key) in enumerate(
        [(rm, key) for rm, key in ((1, "rm_a"), (2, "rm_b")) for _ in range(FILLERS_PER_RM)]
    ):
        code = f"C-RM{rm_number}-{8 + n % FILLERS_PER_RM:02d}"
        c = _rng("filler", code)
        trade_suffix, sector = trades[n % len(trades)]
        trade_name = f"{names[n % len(names)]} {trade_suffix}"
        extras: tuple[ExtraFacility, ...] = ()
        if c.random() < 0.6:
            extras = (
                ExtraFacility(
                    c.choice(("working_capital", "trade_line", "term_loan")),
                    c.choice((500_000, 750_000, 1_000_000, 1_500_000, 2_000_000)),
                    _aed(c.uniform(0.2, 0.75)),
                    c.randint(120, 700),
                ),
            )
        news: tuple[News, ...] = ()
        if c.random() < 0.4:
            news = (News(c.randint(20, 80), "positive", f"{trade_name} marks ten years in business"),)
        fillers.append(
            Scenario(
                code=code,
                rm=rm_key,
                trade_name=trade_name,
                legal_form=c.choice(("LLC", "LLC", "Sole Establishment")),
                emirate=c.choice(_EMIRATES),
                sector=sector,
                turnover_band=c.choice(("AED 5–10m", "AED 10–25m", "AED 25–50m")),
                risk_rating=c.choice(("low", "low", "medium")),
                overdraft_limit_aed=c.choice((150_000, 200_000, 300_000, 400_000, 500_000)),
                overdraft_utilisation=_aed(c.uniform(0.2, 0.75)),
                facilities=extras,
                kyc_due_in_days=c.randint(90, 330),
                typical_payment_aed=c.choice((12_000, 18_000, 25_000, 32_000, 40_000)),
                news=news,
            )
        )
    return fillers


# ------------------------------------------------------------------ people

_FIRST = ("Ahmed", "Fatima", "Khalid", "Mariam", "Rashid", "Noura", "Yousef", "Hessa", "Saeed", "Amna",
          "Tariq", "Latifa", "Hamdan", "Shamma", "Imran", "Priya", "Rohan", "Elena", "Karim", "Reem")
_LAST = ("Al Suwaidi", "Al Hashimi", "Al Marri", "Al Falasi", "Al Qasimi", "Haddad", "Nasser", "Khoury",
         "Menon", "Pillai", "Farouk", "Saleh", "Rahimi", "Al Nuaimi", "Al Shamsi")
_CONTACT_ROLES = ("owner", "finance manager", "authorised signatory")


def _slug(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())[:24]


# ------------------------------------------------------------------ builders


def _users(password: str) -> list[Row]:
    hasher = PasswordHasher()
    team_id = uuid_for("team", TEAM_KEY)
    return [
        {
            "id": uuid_for("user", i.username),
            "username": i.username,
            "display_name": i.display_name,
            "role": i.role,
            "team_id": team_id,
            "password_hash": hasher.hash(password),
        }
        for i in IDENTITIES.values()
    ]


def _relationship_manager(identity: Identity) -> Row:
    return {
        "id": uuid_for("user", identity.username),
        "username": identity.username,
        "display_name": identity.display_name,
        "team_id": uuid_for("team", TEAM_KEY),
    }


def _customer_rows(s: Scenario, seed_day: date, out: Dataset) -> None:
    crm, core = out.crm, out.core_banking
    rng = _rng("customer", s.code)
    fake = Faker("en_US")
    fake.seed_instance(rng.randint(0, 2**31))
    customer_id = uuid_for("customer", s.code)
    rm_id = uuid_for("user", IDENTITIES[s.rm].username)
    day = lambda offset: seed_day + timedelta(days=offset)  # noqa: E731

    crm["customers"].append({
        "id": customer_id, "code": s.code, "trade_name": s.trade_name, "legal_form": s.legal_form,
        "emirate": s.emirate, "sector": s.sector, "turnover_band": s.turnover_band,
        "risk_rating": s.risk_rating, "rm_id": rm_id,
    })

    contact_ids = []
    for n in range(rng.randint(1, 3)):
        first, last = rng.choice(_FIRST), rng.choice(_LAST)
        contact_id = uuid_for("contact", f"{s.code}:{n + 1}")
        contact_ids.append(contact_id)
        crm["contacts"].append({
            "id": contact_id, "customer_id": customer_id, "name": f"{first} {last}",
            "role": _CONTACT_ROLES[n], "email": f"{_slug(first)}.{_slug(last)}@{_slug(s.trade_name)}.example",
            "phone": f"+971 5{rng.randint(0, 8)} {rng.randint(100, 999)} {rng.randint(1000, 9999)}",
        })

    # Facilities: always an overdraft (spec §6.1 needs its utilisation), plus the extras.
    core["facilities"].append({
        "id": uuid_for("facility", f"{s.code}:OD"), "customer_id": customer_id, "kind": "overdraft",
        "limit_aed": _aed(s.overdraft_limit_aed),
        "utilised_aed": _aed(s.overdraft_limit_aed * s.overdraft_utilisation),
        "expires_on": day(rng.randint(150, 365)),
    })
    for n, extra in enumerate(s.facilities):
        core["facilities"].append({
            "id": uuid_for("facility", f"{s.code}:{n + 1}"), "customer_id": customer_id, "kind": extra.kind,
            "limit_aed": _aed(extra.limit_aed), "utilised_aed": _aed(extra.limit_aed * extra.utilisation),
            "expires_on": day(extra.expires_in_days),
        })

    cycle = 365 if s.risk_rating == "high" else 730
    core["kyc_reviews"].append({
        "id": uuid_for("kyc", s.code), "customer_id": customer_id,
        "last_reviewed_on": day(s.kyc_due_in_days - cycle), "next_due_on": day(s.kyc_due_in_days),
        "risk_rating": s.risk_rating,
    })

    # One AED current account with 120+ days of ordinary receipts and payments (FR-103).
    account_id = uuid_for("account", f"{s.code}:CA1")
    core["accounts"].append({
        "id": account_id, "customer_id": customer_id,
        "iban_masked": f"AE** 0230 **** **** **** {rng.randint(1000, 9999)}", "currency": "AED", "kind": "current",
    })
    seq = 0

    def add_transaction(offset: int, amount: Decimal, direction: str, counterparty: str) -> None:
        nonlocal seq
        seq += 1
        core["transactions"].append({
            "id": uuid_for("transaction", f"{s.code}:CA1:{seq}"), "account_id": account_id,
            "booked_on": day(offset), "amount_aed": amount, "direction": direction, "counterparty": counterparty,
        })

    suppliers = [fake.company() for _ in range(6)]
    buyers = [fake.company() for _ in range(6)]
    for offset in range(-HISTORY_DAYS, 1):
        # A receipt on the first day, so the history always spans the full 120 days.
        if offset == -HISTORY_DAYS or rng.random() < 0.55:
            add_transaction(offset, _aed(s.typical_payment_aed * rng.uniform(0.6, 1.8)), "credit", rng.choice(buyers))
        # Payments stay within 0.4–1.6× the typical amount, so only injected ones look unusual.
        if rng.random() < 0.65:
            add_transaction(offset, _aed(s.typical_payment_aed * rng.uniform(0.4, 1.6)), "debit", rng.choice(suppliers))
    if s.unusual_payment:
        amount, days_ago = s.unusual_payment
        add_transaction(-days_ago, _aed(amount), "debit", f"{fake.company()} (equipment purchase)")

    for n, item in enumerate(s.news):
        crm["news_items"].append({
            "id": uuid_for("news", f"{s.code}:{n + 1}"), "customer_id": customer_id,
            "published_on": day(-item.days_ago), "headline": item.headline, "tone": item.tone,
        })

    # CRM history for about a third of the Portfolio: one past Call Report and an open Task.
    if rng.random() < 0.35:
        report_id = uuid_for("call_report", f"{s.code}:1")
        crm["call_reports"].append({
            "id": report_id, "customer_id": customer_id, "rm_id": rm_id, "meeting_date": day(-rng.randint(14, 60)),
            "summary": f"Quarterly review with {s.trade_name}. Discussed trading volumes and cash-flow timing.",
            "needs": ["Visibility of receivables"], "opportunities": [], "risks": [], "batch_id": None,
        })
        crm["follow_up_tasks"].append({
            "id": uuid_for("task", f"{s.code}:1"), "customer_id": customer_id, "call_report_id": report_id,
            "owner_id": rm_id, "description": "Send updated account statement summary to the finance manager",
            "due_date": day(rng.randint(3, 21)), "status": "open", "batch_id": None,
        })


def build_dataset(seed_day: date, demo_password: str | None = None) -> Dataset:
    dataset = Dataset(
        seed_day=seed_day,
        crm={t: [] for t in ("relationship_managers", "customers", "contacts", "call_reports", "follow_up_tasks",
                             "news_items")},
        core_banking={t: [] for t in ("accounts", "transactions", "facilities", "kyc_reviews")},
        assistant={"users": _users(demo_password or get_settings().demo_password)},
    )
    dataset.crm["relationship_managers"] = [_relationship_manager(i) for i in IDENTITIES.values() if i.role == "rm"]
    for scenario in sorted([*SCENARIOS, *filler_scenarios()], key=lambda s: s.code):
        _customer_rows(scenario, seed_day, dataset)
    return dataset
