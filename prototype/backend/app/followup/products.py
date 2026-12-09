"""Linking a Sales Opportunity to a product in the Reference Documents (FR-033, plan §5.5): a
keyword map built from RD-06 to RD-09. No match means no link; the opportunity stays as written."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ProductLink:
    product: str
    doc_id: str
    matched: str  # the words that matched, as written
    plain_name: str  # how an email to the Customer names it


PRODUCTS: tuple[tuple[str, str, str, re.Pattern[str]], ...] = (
    ("Letters of Credit", "RD-06", "Letters of Credit",
     re.compile(r"\bletters? of credit\b|\bdocumentary credits?\b|\b(?:(?:import|sight|usance|standby) )?LCs?\b", re.I)),
    ("Bank Guarantees", "RD-07", "a bank guarantee",
     re.compile(r"\b(?:(?:bank|performance|bid|advance payment) )?(?:bank )?guarantees?\b", re.I)),
    ("SME Working Capital Facility", "RD-08", "a Working Capital Facility",
     re.compile(r"\bworking capital(?: facility)?\b", re.I)),
    ("Term loan (SME Pricing Grid)", "RD-09", "a term loan", re.compile(r"\bterm loans?\b", re.I)),
    ("Overdraft (SME Pricing Grid)", "RD-09", "an overdraft", re.compile(r"\boverdrafts?\b", re.I)),
)


def link_product(text: str) -> ProductLink | None:
    """The first product, in the order above, that the text names."""
    for product, doc_id, plain_name, pattern in PRODUCTS:
        if m := pattern.search(text):
            return ProductLink(product, doc_id, m.group(0), plain_name)
    return None
