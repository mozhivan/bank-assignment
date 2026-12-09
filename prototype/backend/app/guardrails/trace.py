"""How a guardrail result appears in the reasoning trace (AS-5.1): a `guardrail` step named after
the guardrail, with pass or fail and its detail. Outside a recorded response it is a no-op."""

from __future__ import annotations

from app.guardrails.result import GuardResult
from app.tracing.recorder import current_recorder


def record_guard(result: GuardResult) -> None:
    recorder = current_recorder()
    if recorder is None:
        return
    outcome = "blocked" if result.blocked else ("passed" if result.passed else "flagged")
    recorder.add("guardrail", result.name, output_summary=outcome, passed=result.passed, detail=dict(result.detail))
