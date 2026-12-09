"""What every guardrail returns (plan §5.8): `GuardResult {name, passed, detail, blocked}`.
`passed` says whether the check found nothing; `blocked` whether the flow must stop. A dropped
passage, for instance, fails the check without blocking the answer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GuardResult:
    name: str
    passed: bool
    detail: dict[str, Any] = field(default_factory=dict)
    blocked: bool = False


class GuardrailBlocked(Exception):
    """Raised by the pipeline when a guardrail blocks; already traced and audited by then."""

    def __init__(self, result: GuardResult) -> None:
        super().__init__(f"blocked by {result.name}")
        self.result = result
