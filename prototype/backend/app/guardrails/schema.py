"""Output schema validation (FR-054): every structured model output is validated whole against
its schema (app/schemas/llm.py). An invalid one is rejected and never shown in part."""

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.guardrails.result import GuardResult

M = TypeVar("M", bound=BaseModel)


class SchemaValidator:
    name = "schema_validator"

    def validate(self, schema: type[M], raw: str | dict[str, Any]) -> tuple[M | None, GuardResult]:
        try:
            value = schema.model_validate_json(raw) if isinstance(raw, str) else schema.model_validate(raw)
        except ValidationError as exc:
            errors = [f"{'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['type']}" for e in exc.errors()][:5]
            return None, GuardResult(
                self.name, passed=False, blocked=True, detail={"schema": schema.__name__, "errors": errors}
            )
        return value, GuardResult(self.name, passed=True, detail={"schema": schema.__name__})
