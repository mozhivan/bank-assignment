"""Ticket 43: each sample's Meeting Notes name a person who is a seeded Contact, with the same
role, of the Customer the sample is paired with, so the RM can tick who attended (AS-4.1, FR-030)."""

from __future__ import annotations

import re
from datetime import date

import pytest

from app.followup.samples import load_samples
from seed.generators import build_dataset

DATASET = build_dataset(date(2026, 12, 10))
# The README pairs MN-1 with Gulf Pearl; MN-2 is the logistics Customer, MN-3 a catering one.
PAIRED = {"MN-1": "C-RM1-02", "MN-2": "C-RM1-03", "MN-3": "sector:Catering"}


def customer(key: str) -> dict:
    customers = DATASET.crm["customers"]
    if key.startswith("sector:"):
        return next(c for c in customers if c["sector"] == key.removeprefix("sector:"))
    return next(c for c in customers if c["code"] == key)


@pytest.mark.parametrize("sample_id", sorted(PAIRED))
def test_AS_4_1_each_sample_names_a_seeded_contact_of_its_customer(sample_id):
    notes = load_samples()[sample_id].notes
    first, role = re.search(r"\b([A-Z][a-z]+) \(([a-z ]+)\)", notes).groups()
    paired = customer(PAIRED[sample_id])
    contacts = [(c["name"], c["role"]) for c in DATASET.crm["contacts"] if c["customer_id"] == paired["id"]]
    assert any(name.split()[0] == first and r == role for name, r in contacts), (paired["trade_name"], first, role, contacts)
