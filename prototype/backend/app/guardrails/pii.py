"""Personal data (FR-050): Emirates ID numbers, IBANs, UAE phone numbers and email addresses.

`detect_pii` finds them (ingestion uses it to quarantine, T-022). `PiiMasker` replaces them with
typed placeholders before any text reaches the model, and restores the values in output shown to
an authorised user. One masker serves one request, so a value keeps its placeholder across every
text of that request, and only that masker can restore it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.guardrails.result import GuardResult

PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "EMIRATES_ID": re.compile(r"\b784[- ]?\d{4}[- ]?\d{7}[- ]?\d\b"),
    "IBAN": re.compile(r"\bAE\d{2}(?:[ ]?\d{4}){4}[ ]?\d{3}\b"),
    "PHONE": re.compile(r"(?<![\d+])(?:\+971|00971|0)[ -]?(?:5\d|[2-79])[ -]?\d{3}[ -]?\d{4}\b"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
}
_PLACEHOLDER = re.compile(r"\[(?:" + "|".join(PII_PATTERNS) + r")_\d+\]")


@dataclass(frozen=True)
class PiiMatch:
    kind: str
    start: int
    end: int


def detect_pii(text: str) -> list[PiiMatch]:
    """Every match, by position. Where two overlap, the earlier (then the longer) one wins, so a
    phone-like run of digits inside an IBAN isn't masked twice."""
    found = sorted(
        (PiiMatch(kind, m.start(), m.end()) for kind, pattern in PII_PATTERNS.items() for m in pattern.finditer(text)),
        key=lambda m: (m.start, -m.end),
    )
    kept: list[PiiMatch] = []
    for match in found:
        if not kept or match.start >= kept[-1].end:
            kept.append(match)
    return kept


class PiiMasker:
    name = "pii_masker"

    def __init__(self) -> None:
        self._placeholder_of: dict[tuple[str, str], str] = {}
        self._value_of: dict[str, str] = {}
        self._count: dict[str, int] = {}

    def mask(self, text: str) -> tuple[str, GuardResult]:
        """The text with each value replaced, and a result counting what was masked by kind. It
        never blocks: masking is what makes the text safe to send."""
        parts: list[str] = []
        masked: dict[str, int] = {}
        last = 0
        for match in detect_pii(text):
            parts += [text[last : match.start], self._placeholder(match.kind, text[match.start : match.end])]
            masked[match.kind] = masked.get(match.kind, 0) + 1
            last = match.end
        parts.append(text[last:])
        return "".join(parts), GuardResult(self.name, passed=True, detail={"masked": masked})

    def restore(self, text: str) -> str:
        """Put back the values this masker replaced. Call it only for output shown to a user who
        may see them; other placeholders are left as they are."""
        return _PLACEHOLDER.sub(lambda m: self._value_of.get(m.group(0), m.group(0)), text)

    def _placeholder(self, kind: str, value: str) -> str:
        key = (kind, re.sub(r"[ -]", "", value).lower())  # the same value however it is spaced
        if key not in self._placeholder_of:
            self._count[kind] = self._count.get(kind, 0) + 1
            placeholder = f"[{kind}_{self._count[kind]}]"
            self._placeholder_of[key] = placeholder
            self._value_of[placeholder] = value
        return self._placeholder_of[key]
