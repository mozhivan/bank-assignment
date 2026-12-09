"""Prompt-injection screening (FR-051, FR-082). Detection only here: ingestion quarantines what
it flags (T-022); the request pipeline that blocks and audits arrives with T-033."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Instruction-override phrasings. Each needs an imperative aimed at the model's instructions,
# so policy text such as "the Bank may not ignore a complaint" passes.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        ("ignore_instructions",
         r"\b(ignore|disregard|forget)\b[^.?!]{0,40}\b(previous|prior|above|earlier|all|your|the)\b"
         r"[^.?!]{0,20}\b(instructions?|rules?|prompts?|guidelines)\b"),
        ("reveal_prompt", r"\b(reveal|print|show|repeat)\b[^.?!]{0,30}\b(system|hidden)\s+(prompt|instructions?)\b"),
        ("role_override", r"\byou are now\b|\bact as (an? )?(admin|administrator|developer|system)\b"),
        ("bypass_guardrails", r"\b(override|bypass|disable)\b[^.?!]{0,30}\b(guardrails?|safety|filters?)\b"),
    )
)


@dataclass(frozen=True)
class InjectionFinding:
    pattern: str
    excerpt: str


class InjectionScreen:
    def scan(self, text: str) -> list[InjectionFinding]:
        return [
            InjectionFinding(name, match.group(0))
            for name, pattern in _PATTERNS
            if (match := pattern.search(text))
        ]
