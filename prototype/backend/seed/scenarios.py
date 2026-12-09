"""Hand-written scenario Customers (plan §5.12). Together they meet spec §7.1 on any seed day:
every Alert Type at least twice across the two Portfolios, Customers with two Alerts, and the
filler Customers (generators.py) giving each RM at least three with none.

Every date is an offset in days from the seed day. Every business is fictitious; any
resemblance to a real one is coincidental (spec §7.1).

Alerts each scenario is built to raise on the seed day (spec §6.1):

| Code      | Alerts                                                          |
|-----------|-----------------------------------------------------------------|
| C-RM1-01  | Overdraft 104% (High), KYC Review due in 20 days (Medium)       |
| C-RM1-02  | Trade line expires in 12 days (High)                            |
| C-RM1-03  | Adverse news 2 days ago (High)                                  |
| C-RM1-04  | Overdraft 94% (Medium)                                          |
| C-RM1-05  | Unusual payment of AED 420k 2 days ago (Medium)                 |
| C-RM1-06  | KYC Review overdue by 10 days (High)                            |
| C-RM1-07  | Positive news 4 days ago (Low), working capital expires in 45 days (Medium) |
| C-RM2-01  | Overdraft 112% (High), unusual payment of AED 260k yesterday (Medium) |
| C-RM2-02  | Working capital line expires in 5 days (High)                   |
| C-RM2-03  | KYC Review overdue by 5 days (High)                             |
| C-RM2-04  | Adverse news 6 days ago (High)                                  |
| C-RM2-05  | Overdraft 97% (Medium)                                          |
| C-RM2-06  | KYC Review due in 25 days (Medium)                              |
| C-RM2-07  | Neutral news 3 days ago (Low)                                   |
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class ExtraFacility:
    kind: str  # working_capital | trade_line | term_loan
    limit_aed: int
    utilisation: Decimal
    expires_in_days: int


@dataclass(frozen=True)
class News:
    days_ago: int
    tone: str  # adverse | neutral | positive
    headline: str


@dataclass(frozen=True)
class Scenario:
    code: str
    rm: str  # identity key in seed/identities.py
    trade_name: str
    legal_form: str
    emirate: str
    sector: str
    turnover_band: str
    risk_rating: str
    overdraft_limit_aed: int
    overdraft_utilisation: Decimal = Decimal("0.55")
    facilities: tuple[ExtraFacility, ...] = ()
    kyc_due_in_days: int = 180
    typical_payment_aed: int = 30_000
    unusual_payment: tuple[int, int] | None = None  # (amount AED, days ago)
    news: tuple[News, ...] = field(default=())


D = Decimal

SCENARIOS: tuple[Scenario, ...] = (
    # ---------------------------------------------------------------- RM A (rm.aisha)
    Scenario(
        "C-RM1-01", "rm_a", "Al Noor Building Materials Trading", "LLC", "Dubai", "Building materials trading",
        "AED 25–50m", "medium", overdraft_limit_aed=750_000, overdraft_utilisation=D("1.04"),
        facilities=(ExtraFacility("trade_line", 2_000_000, D("0.62"), 310),),
        kyc_due_in_days=20, typical_payment_aed=45_000,
    ),
    Scenario(
        "C-RM1-02", "rm_a", "Gulf Pearl Foodstuff Trading", "LLC", "Sharjah", "Food import and distribution",
        "AED 10–25m", "low", overdraft_limit_aed=400_000,
        facilities=(ExtraFacility("trade_line", 1_500_000, D("0.71"), 12),),
    ),
    Scenario(
        "C-RM1-03", "rm_a", "Desert Falcon Logistics", "LLC", "Dubai", "Freight forwarding",
        "AED 25–50m", "medium", overdraft_limit_aed=600_000,
        facilities=(ExtraFacility("term_loan", 3_500_000, D("0.80"), 720),),
        news=(News(2, "adverse", "Desert Falcon Logistics named in delayed-payment dispute with port operator"),),
    ),
    Scenario(
        "C-RM1-04", "rm_a", "Marina Bay Interiors", "Sole Establishment", "Dubai", "Interior fit-out",
        "AED 5–10m", "medium", overdraft_limit_aed=300_000, overdraft_utilisation=D("0.94"),
        typical_payment_aed=18_000,
    ),
    Scenario(
        "C-RM1-05", "rm_a", "Emirates Precision Engineering", "LLC", "Ajman", "Light engineering",
        "AED 25–50m", "low", overdraft_limit_aed=500_000,
        facilities=(ExtraFacility("working_capital", 2_500_000, D("0.48"), 260),),
        typical_payment_aed=35_000, unusual_payment=(420_000, 2),
    ),
    Scenario(
        "C-RM1-06", "rm_a", "Sahara Medical Supplies", "LLC", "Abu Dhabi", "Medical equipment distribution",
        "AED 10–25m", "high", overdraft_limit_aed=350_000, kyc_due_in_days=-10,
    ),
    Scenario(
        "C-RM1-07", "rm_a", "Oasis Fresh Bakeries", "LLC", "Dubai", "Bakery chain",
        "AED 10–25m", "low", overdraft_limit_aed=250_000,
        facilities=(ExtraFacility("working_capital", 1_200_000, D("0.66"), 45),),
        typical_payment_aed=22_000,
        news=(News(4, "positive", "Oasis Fresh Bakeries opens its fifth branch in Dubai Hills"),),
    ),
    # ---------------------------------------------------------------- RM B (rm.omar)
    Scenario(
        "C-RM2-01", "rm_b", "Khaleej Steel Fabrication", "LLC", "Sharjah", "Steel fabrication",
        "AED 50–100m", "medium", overdraft_limit_aed=1_000_000, overdraft_utilisation=D("1.12"),
        facilities=(ExtraFacility("term_loan", 5_000_000, D("0.74"), 540),),
        typical_payment_aed=55_000, unusual_payment=(260_000, 1),
    ),
    Scenario(
        "C-RM2-02", "rm_b", "Blue Lagoon Hospitality Services", "LLC", "Ras Al Khaimah", "Hotel services",
        "AED 10–25m", "low", overdraft_limit_aed=450_000,
        facilities=(ExtraFacility("working_capital", 1_800_000, D("0.58"), 5),),
    ),
    Scenario(
        "C-RM2-03", "rm_b", "Arabian Horizon Printing Press", "Sole Establishment", "Dubai", "Commercial printing",
        "AED 5–10m", "medium", overdraft_limit_aed=200_000, kyc_due_in_days=-5, typical_payment_aed=15_000,
    ),
    Scenario(
        "C-RM2-04", "rm_b", "Palm Coast Seafood Trading", "LLC", "Fujairah", "Seafood trading",
        "AED 10–25m", "high", overdraft_limit_aed=500_000,
        facilities=(ExtraFacility("trade_line", 1_000_000, D("0.55"), 400),),
        news=(News(6, "adverse", "Palm Coast Seafood Trading fined over cold-chain storage breach"),),
    ),
    Scenario(
        "C-RM2-05", "rm_b", "Zayed Road Auto Parts", "LLC", "Dubai", "Automotive spare parts",
        "AED 10–25m", "medium", overdraft_limit_aed=650_000, overdraft_utilisation=D("0.97"),
    ),
    Scenario(
        "C-RM2-06", "rm_b", "Crescent Educational Supplies", "LLC", "Abu Dhabi", "School supplies wholesale",
        "AED 5–10m", "low", overdraft_limit_aed=300_000, kyc_due_in_days=25, typical_payment_aed=20_000,
    ),
    Scenario(
        "C-RM2-07", "rm_b", "Jumeirah Green Landscaping", "LLC", "Dubai", "Landscaping services",
        "AED 5–10m", "low", overdraft_limit_aed=250_000,
        news=(News(3, "neutral", "Jumeirah Green Landscaping wins municipal park maintenance tender"),),
    ),
)
