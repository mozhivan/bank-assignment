"""Alerts on the seeded data (T-040): AS-2.3, FR-010, NFR-002. The rules read the data through
the adapters and must agree with the independent reading of spec §6.1 in the seed tests."""

from __future__ import annotations

from app.alerts.data import load_portfolio_data
from app.alerts.model import AlertType, Severity
from app.alerts.rules import detect_alerts, load_rules
from app.alerts.scoring import rank_customers
from seed.identities import RM_A, TEAM_LEAD
from tests.conftest import SEED_DAY
from tests.principals import principal_of
from tests.spec_reference import reference_alerts


async def test_AS_2_3_an_overdraft_at_104_percent_raises_a_high_overdraft_limit_breach(app, seeded):
    rm_a = await principal_of(app, seeded, RM_A)
    portfolio = await load_portfolio_data(app.state.databases, rm_a, SEED_DAY, load_rules())

    [c_rm1_01] = [c for c in portfolio if c.code == "C-RM1-01"]
    breaches = [a for a in detect_alerts(c_rm1_01, SEED_DAY, load_rules()) if a.alert_type == AlertType.OVERDRAFT]
    assert [(a.severity, a.figures["utilisation_pct"]) for a in breaches] == [(Severity.HIGH, 104.0)]


async def test_FR_010_NFR_002_the_rules_agree_with_spec_6_1_on_every_seeded_customer_and_repeat_exactly(app, seeded):
    lead = await principal_of(app, seeded, TEAM_LEAD)  # both Portfolios
    rules = load_rules()
    portfolio = await load_portfolio_data(app.state.databases, lead, SEED_DAY, rules)

    found = {c.code: sorted((a.alert_type.value, a.severity.value) for a in detect_alerts(c, SEED_DAY, rules)) for c in portfolio}
    expected = {code: sorted(alerts) for code, alerts in reference_alerts(seeded, SEED_DAY).items()}
    assert {code: alerts for code, alerts in found.items() if alerts} == expected

    first = rank_customers([(c, detect_alerts(c, SEED_DAY, rules)) for c in portfolio], rules)
    again = rank_customers(
        [(c, detect_alerts(c, SEED_DAY, rules)) for c in await load_portfolio_data(app.state.databases, lead, SEED_DAY, rules)],
        rules,
    )
    assert first == again  # same data and day: same Alerts, scores and order (NFR-002)
    assert first[0].priority_score >= first[-1].priority_score
