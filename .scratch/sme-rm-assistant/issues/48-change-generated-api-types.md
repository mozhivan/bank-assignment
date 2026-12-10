# 48: Generate the frontend's API types from the backend's OpenAPI schema

**Task:** change request (user, 2026-12-10) · **Track:** change · **Source:** [`specs/plan.md`](../../../specs/plan.md) §7 ("the frontend's typed client is generated from" the OpenAPI schema)

**Delivers:** plan §7 as written; FR-131 kept; closes the OPEN entry "The frontend's API types are written by hand, not generated as plan §7 says" in `logs/05-prototype-build.md`

**Blocked by:** none

**Status:** done

## Why

- The frontend's types in `prototype/frontend/src/lib/*.ts` and its test fixtures in `src/test/fixtures/` are typed by hand.
- Nothing checks them against the backend's real responses. A renamed field passes both test suites and breaks only in the browser.
- Tickets 43 and 44 already needed hand edits to the fixtures.

The live schema (checked 2026-12-10) has 23 routes:
- 8 are typed: health, the sign-in routes, `me`, customers and traces.
- 13 return plain dicts, so the schema says only "an object":
  - `GET /api/digest`
  - `GET /api/qa/questions`, `GET /api/qa/passages/{id}`
  - `POST /api/followup`, `POST /api/followup/upload`, `GET /api/followup/samples`
  - `GET /api/drafts`, `GET /api/drafts/{id}`, `POST .../approve`, `POST .../reject`
  - `GET /api/outbox`
  - `GET /api/kb/documents`, `GET /api/kb/ingestion-runs`
- `POST /api/qa/ask` is a server-sent event stream, with no schema.
- `POST /api/auth/logout` returns no body, which is fine.

## What to build

- **Backend:**
  - Add a Pydantic response model to each of the 13 dict routes. Each model describes what the route returns today; no response changes shape.
  - Publish the Q&A stream's event payloads (its token, citations, outcome and done events, as the stream sends them today) as named schemas in the OpenAPI document, for example through `openapi_extra` or by adding them to the components.
- **Frontend:**
  - Generate `src/lib/api-types.ts` from the schema with `openapi-typescript`, which generates types only, with no runtime client.
  - Add a package script for it, and a `make`/`dev.py` command that regenerates it from the running backend or from the app's schema without a server.
  - The hooks in `src/lib/*.ts` keep their names and shapes, but take their response types from `api-types.ts` instead of declaring their own. The frontend's own types (view state, formatting) stay where they are.
- **Contract check:** `make test`, and so CI, fails when the committed `api-types.ts` differs from what the current backend generates. Do it in a test that dumps the schema without a server, so it runs inside the existing test containers.
- **Fixtures:** the frontend fixtures are typed against the generated types, so a fixture that no longer matches the backend fails the typecheck.
- **Docs:** plan §7 says how to regenerate the types and that CI checks them. Log the choice of tool and how the stream events are published.

## Acceptance criteria

- [x] Every route that returns JSON has a named response schema in `/api/openapi.json`, and the Q&A stream's events are named schemas too.
- [x] `src/lib/api-types.ts` is generated, committed, and is where the frontend's response types come from. `npx tsc -b` is clean.
- [x] Changing a backend response field without regenerating fails `make test`. Regenerating then fails the frontend typecheck wherever the old field is used. Show this once by hand and record it in the log.
- [x] The existing backend, frontend and eval tests pass unchanged in behaviour, the coverage matrix still shows 0 missing, and a browser check of every page shows the same data as before.
- [x] The OPEN entry is closed in the log, and plan §7 matches what was built.

## Human checks

None.

## Comments

**2026-12-10, Claude:**
- **Fixture check:** the fixtures are checked against the backend's response models in a backend test, not in the typecheck, because TypeScript widens the string literals of imported JSON. The CHOICE entry in the log explains this, and the check found two drifted fixtures.
- **Generator:** it runs through `pnpm dlx` in a new `api-types` Compose service, because it needs TypeScript 5. See the PROBLEM entry in the log.
- **Before and after:** the 34 live responses are the same, apart from the `Z` spelling of UTC timestamps.
