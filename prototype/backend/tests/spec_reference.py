"""Spec §6.1 read independently of the product's rules (app/alerts/), written while the seed
data was built (T-010). The seed tests use it to check the Alert distribution, and the alert
tests use it as the truth the rules must agree with."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal


def reference_alerts(dataset, day: date) -> dict[str, list[tuple[str, str]]]:
    """Spec §6.1 evaluated directly over the data set's rows. Returns customer code →
    [(Alert Type, severity)]."""
    crm, core = dataset.crm, dataset.core_banking
    code = {c["id"]: c["code"] for c in crm["customers"]}
    alerts: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for f in core["facilities"]:
        if f["kind"] == "overdraft":
            used = f["utilised_aed"] / f["limit_aed"]
            if used > 1:
                alerts[code[f["customer_id"]]].append(("Overdraft Limit Breach", "High"))
            elif used > Decimal("0.9"):
                alerts[code[f["customer_id"]]].append(("Overdraft Limit Breach", "Medium"))
        days = (f["expires_on"] - day).days
        if 0 <= days <= 30:
            alerts[code[f["customer_id"]]].append(("Facility Expiry", "High"))
        elif 31 <= days <= 60:
            alerts[code[f["customer_id"]]].append(("Facility Expiry", "Medium"))

    for k in core["kyc_reviews"]:
        days = (k["next_due_on"] - day).days
        if days < 0:
            alerts[code[k["customer_id"]]].append(("KYC Review Due", "High"))
        elif days <= 30:
            alerts[code[k["customer_id"]]].append(("KYC Review Due", "Medium"))

    owner = {a["id"]: a["customer_id"] for a in core["accounts"]}
    debits: dict = defaultdict(list)
    for t in core["transactions"]:
        if t["direction"] == "debit":
            debits[owner[t["account_id"]]].append(t)
    for customer_id, rows in debits.items():
        recent = [t for t in rows if 0 <= (day - t["booked_on"]).days < 3]
        baseline = [t["amount_aed"] for t in rows if 3 <= (day - t["booked_on"]).days < 93]
        average = sum(baseline) / len(baseline)
        if any(t["amount_aed"] > 3 * average and t["amount_aed"] > 100_000 for t in recent):
            alerts[code[customer_id]].append(("Unusual Payment", "Medium"))

    for n in crm["news_items"]:
        if 0 <= (day - n["published_on"]).days < 7:
            severity = "High" if n["tone"] == "adverse" else "Low"
            alerts[code[n["customer_id"]]].append(("Customer News", severity))
    return alerts
