"""
Layer 2 (Semantic): Golden fixture tests for all five functions.

Runs each JSON fixture against the provided implementation.
By default runs against CorrectImpl (must all pass).
Anti-implementations are tested in layer3_invariants/.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

import pytest

from anti.correct import CorrectImpl
from conformance.helpers import make_consent_grant, make_provenance

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixtures() -> list[tuple[str, dict]]:
    fixtures = []
    for path in sorted(FIXTURES_DIR.glob("*.json")):
        with open(path) as f:
            fixture = json.load(f)
        fixtures.append((path.stem, fixture))
    return fixtures


def _make_impl_for(fixture: dict) -> CorrectImpl:
    """Create implementation with or without consent based on fixture needs."""
    impl = CorrectImpl()
    if fixture.get("requires_consent", False):
        impl.add_consent_grant(make_consent_grant(
            subject_id="subject-1",
            operations=["ingest", "query", "replay", "export"],
        ))
    return impl


def _get_nested(data: dict, dotted_key: str) -> Any:
    """Get nested dict value via dot notation e.g. 'data.error_code'."""
    keys = dotted_key.split(".")
    current = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


@pytest.mark.parametrize("name,fixture", load_fixtures())
def test_fixture(name: str, fixture: dict) -> None:
    impl = _make_impl_for(fixture)
    func_name = fixture["function"]
    idempotency_test = fixture.get("idempotency_test", False)
    setup = fixture.get("setup")
    expected = fixture["expected"]

    # Build inputs
    inputs = dict(fixture.get("input", {}))

    # Handle setup: some fixtures need a commit first to get an audit_id
    if setup == "commit_first":
        committed = impl.commit("app.setup_event", {"setup": True})
        inputs["audit_id"] = committed["audit_id"]

    # Add provenance if not present for ingest
    if func_name == "ingest" and "provenance" not in inputs:
        inputs["provenance"] = make_provenance()

    # For idempotency test: call twice with same key
    if idempotency_test:
        key = str(uuid.uuid4())
        result1 = getattr(impl, func_name)(**inputs, idempotency_key=key)
        result2 = getattr(impl, func_name)(**inputs, idempotency_key=key)
        assert result1["audit_id"] == result2["audit_id"], (
            f"Idempotency violation: two calls with same key returned "
            f"different audit_ids"
        )
        return

    # Call the function
    result = getattr(impl, func_name)(**inputs)

    # Check expected fields
    for key, expected_value in expected.items():
        if key == "has_audit_id":
            if expected_value:
                assert result.get("audit_id", "").startswith("urn:aevum:audit:"), (
                    f"Fixture '{name}': expected audit_id with urn:aevum:audit: prefix"
                )
        elif key == "idempotent":
            pass  # handled above
        elif "." in key:
            actual = _get_nested(result, key)
            assert actual == expected_value, (
                f"Fixture '{name}': {key} = {actual!r}, expected {expected_value!r}"
            )
        else:
            actual = result.get(key)
            assert actual == expected_value, (
                f"Fixture '{name}': {key} = {actual!r}, expected {expected_value!r}"
            )
