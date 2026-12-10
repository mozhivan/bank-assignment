"""Ticket 48, plan §7: the frontend's API types are generated from the backend's OpenAPI schema.
Every JSON response is a named schema, and the schema the frontend was generated from
(`prototype/frontend/src/lib/openapi.json`, mounted at REPO_ROOT) is the backend's current one, so
a backend change that the frontend hasn't caught up with fails `make test`."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from app.adapters.crm import CustomerProfile, CustomerSummary
from app.api.traces import TraceView
from app.main import create_app
from app.schemas import api

REPO = Path(os.environ["REPO_ROOT"]) if "REPO_ROOT" in os.environ else Path(__file__).resolve().parents[4]
SNAPSHOT = REPO / "prototype" / "frontend" / "src" / "lib" / "openapi.json"
TYPES = SNAPSHOT.with_name("api-types.ts")
QA_EVENTS = {"TokenEvent", "CitationsEvent", "FollowupsEvent", "ErrorEvent", "TraceEvent"}


def test_every_json_response_is_a_named_schema():
    unnamed = []
    for path, operations in create_app().openapi()["paths"].items():
        for method, operation in operations.items():
            success = next(r for code, r in operation["responses"].items() if code.startswith("2"))
            for body in success.get("content", {}).values():
                schema = body["schema"]
                if "$ref" not in schema and "$ref" not in schema.get("items", {}):
                    unnamed.append(f"{method.upper()} {path}")
    assert unnamed == []


def test_the_qa_stream_publishes_its_events():
    schema = create_app().openapi()
    stream = schema["paths"]["/api/qa/ask"]["post"]["responses"]["200"]["content"]["text/event-stream"]["schema"]
    assert stream == {"$ref": "#/components/schemas/QaEvent"}
    components = schema["components"]["schemas"]
    assert {ref["$ref"].rsplit("/", 1)[1] for ref in components["QaEvent"]["oneOf"]} == QA_EVENTS
    assert QA_EVENTS <= components.keys()


def test_the_frontend_was_generated_from_the_current_schema():
    committed = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert committed == create_app().openapi(), (
        "The API schema changed: run `python scripts/dev.py api-types` and commit "
        "prototype/frontend/src/lib/openapi.json and api-types.ts."
    )


def test_the_frontend_types_were_generated_from_the_committed_schema():
    digest = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    first_line = TYPES.read_text(encoding="utf-8").splitlines()[0]
    assert digest in first_line, "api-types.ts is older than openapi.json: run `python scripts/dev.py api-types`."


FIXTURES = SNAPSHOT.parent.parent / "test" / "fixtures"


def _fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_the_frontend_fixtures_match_the_response_models():
    """The frontend's component tests answer from these fixtures; a fixture the backend would no
    longer send fails here, not in the browser."""
    followup, kb, answers = _fixture("followup.json"), _fixture("kb.json"), _fixture("qa-answers.json")
    api.Digest.model_validate(_fixture("digest-aisha.json"))
    api.Catalogue.model_validate(_fixture("qa-catalogue.json"))
    api.Samples.model_validate(_fixture("followup-samples.json"))
    TypeAdapter(list[CustomerSummary]).validate_python(followup["customers"])
    CustomerProfile.model_validate(followup["customer"])
    api.Batch.model_validate(followup["batch"])
    api.KbDocuments.model_validate(kb["rm"])
    api.KbDocuments.model_validate(kb["lead"])
    api.IngestionRuns.model_validate(kb["runs"])
    api.Passage.model_validate(answers.pop("passage"))
    for answer in answers.values():
        for name, data in answer["rest"]:
            api.QA_EVENTS[name].model_validate(data)
    TraceView.model_validate(_fixture("trace-qa.json"))
