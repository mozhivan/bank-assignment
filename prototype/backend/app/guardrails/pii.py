"""Personal-data detection (FR-050). The four kinds the spec names: Emirates ID numbers, IBANs,
UAE phone numbers and email addresses. Masking with typed placeholders builds on this (T-033)."""

from __future__ import annotations

import re
from dataclasses import dataclass

PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "EMIRATES_ID": re.compile(r"\b784[- ]?\d{4}[- ]?\d{7}[- ]?\d\b"),
    "IBAN": re.compile(r"\bAE\d{2}(?:[ ]?\d{4}){4}[ ]?\d{3}\b"),
    "PHONE": re.compile(r"(?<![\d+])(?:\+971|00971|0)[ -]?(?:5\d|[2-79])[ -]?\d{3}[ -]?\d{4}\b"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
}


@dataclass(frozen=True)
class PiiMatch:
    kind: str
    start: int
    end: int


def detect_pii(text: str) -> list[PiiMatch]:
    matches = [
        PiiMatch(kind, m.start(), m.end()) for kind, pattern in PII_PATTERNS.items() for m in pattern.finditer(text)
    ]
    return sorted(matches, key=lambda m: m.start)
