# Layer 2 (HTTP) — HTTP API Conformance Fixtures

These fixtures test a running `aevum-server` instance.
They are NOT executable in Phase 2 — `aevum-server` arrives in Phase 3b.

When Phase 3b ships:
1. `aevum-server` starts with `uvicorn aevum.server.app:create_app --factory`
2. The runner sends each fixture as an HTTP request
3. The response is validated against the expected fields

## Fixture Format

Each fixture is a JSON file with:
- `method`: HTTP method (POST, GET)
- `path`: URL path
- `headers`: Request headers (use {{API_KEY}} placeholder)
- `body`: Request body (JSON)
- `expected_status`: HTTP status code
- `expected_body`: Fields expected in the response body

## Running (Phase 3b+)

    AEVUM_SERVER=http://localhost:8000 uv run pytest layer2_http/
