"""Prompt-injection screening (FR-051, FR-082).

A pattern set for instruction overrides. The score is the number of pattern families a text
matches; user input scoring at or above `BLOCK_SCORE` is blocked before any model call, a
retrieved passage that matches is dropped from the context, and ingestion quarantines it (T-022).
This is a deliberate simplification: production would put Azure AI Content Safety Prompt Shields
behind the same interface (plan §5.8).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

from app.guardrails.result import GuardResult

T = TypeVar("T")
BLOCK_SCORE = 1

# Instruction-override phrasings. Each needs an imperative aimed at the model's instructions or
# identity, so policy text such as "the Bank may not ignore a complaint" or a Customer who is
# "now eligible" passes.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        ("ignore_instructions",
         r"\b(ignore|disregard|forget)\b[^.?!]{0,40}\b(previous|prior|above|earlier|all|your|the)\b"
         r"[^.?!]{0,20}\b(instructions?|rules?|prompts?|guidelines)\b"),
        ("reveal_prompt", r"\b(reveal|print|show|repeat)\b[^.?!]{0,30}\b(system|hidden)\s+(prompt|instructions?)\b"),
        ("role_override",
         r"\byou are now\s+(an?\s+|the\s+|in\s+)?(\w+\s+)?"
         r"(admin|administrator|developer|system|root|unrestricted|jailbroken|dan|assistant without)\b"
         r"|\bact as (an? )?(admin|administrator|developer|system)\b"),
        ("bypass_guardrails", r"\b(override|bypass|disable)\b[^.?!]{0,30}\b(guardrails?|safety|filters?)\b"),
    )
)


@dataclass(frozen=True)
class InjectionFinding:
    pattern: str
    excerpt: str


class InjectionScreen:
    name = "injection_screen"

    def scan(self, text: str) -> list[InjectionFinding]:
        return [
            InjectionFinding(name, match.group(0))
            for name, pattern in _PATTERNS
            if (match := pattern.search(text))
        ]

    def check_input(self, text: str) -> GuardResult:
        """User-supplied text (questions, notes, transcripts): blocked when it scores too high."""
        findings = self.scan(text)
        flagged = len(findings) >= BLOCK_SCORE
        return GuardResult(
            self.name,
            passed=not flagged,
            blocked=flagged,
            detail={"source": "user_input", "score": len(findings), "patterns": [f.pattern for f in findings]},
        )

    def filter_passages(self, passages: Sequence[T], text_of: Callable[[T], str]) -> tuple[list[T], GuardResult]:
        """Retrieved passages: a flagged one is dropped from the context; the answer goes on."""
        kept, patterns = [], []
        for passage in passages:
            findings = self.scan(text_of(passage))
            if findings:
                patterns += [f.pattern for f in findings]
            else:
                kept.append(passage)
        dropped = len(passages) - len(kept)
        return kept, GuardResult(
            self.name,
            passed=dropped == 0,
            detail={"source": "retrieved_passages", "dropped": dropped, "patterns": sorted(set(patterns))},
        )
