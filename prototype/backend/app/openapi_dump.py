"""Print the API's OpenAPI schema, without starting a server (ticket 48).

`python scripts/dev.py api-types` runs this in the backend image, saves the output as
`prototype/frontend/src/lib/openapi.json`, and generates the frontend's types from it.
"""

from __future__ import annotations

import json
import sys
from typing import Any

from app.main import create_app


def schema_json(schema: dict[str, Any]) -> str:
    return json.dumps(schema, indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    sys.stdout.write(schema_json(create_app().openapi()))
