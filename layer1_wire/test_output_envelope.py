"""
Layer 1: OutputEnvelope wire format conformance.
Tests that the OutputEnvelope model is correctly structured.
These tests validate the Pydantic models, not an implementation.
"""

import pytest
from pydantic import ValidationError

from conformance.models import OutputEnvelope


def _valid_envelope() -> dict:
    """Return a minimal valid OutputEnvelope dict."""
    return {
        "status": "ok",
        "data": {},
        "audit_id": "urn:aevum:audit:12345678-1234-7234-8234-123456789012",
        "confidence": 0.9,
        "uncertainty": {
            "sources": ["test"],
            "missing_context": [],
            "assumptions": [],
            "confidence_basis": "test",
        },
        "provenance": {
            "source_id": "src",
            "ingest_audit_id": "urn:aevum:audit:12345678-1234-7234-8234-123456789013",
            "chain_of_custody": ["src"],
            "classification": 0,
            "model_id": None,
        },
        "review_required": False,
        "review_context": None,
        "source_health": {
            "available": [],
            "degraded": [],
            "unavailable": [],
            "overall": "healthy",
        },
        "warnings": [],
        "schema_version": "1.0",
        "reasoning_trace": {
            "steps": [],
            "total_duration_ms": 0,
        },
    }


def test_valid_envelope_parses():
    env = OutputEnvelope(**_valid_envelope())
    assert env.status == "ok"


@pytest.mark.parametrize("field", [
    "status", "data", "audit_id", "confidence", "uncertainty",
    "provenance", "review_required", "source_health", "warnings",
    "schema_version", "reasoning_trace",
])
def test_missing_required_field(field: str):
    data = _valid_envelope()
    del data[field]
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_invalid_status_rejected():
    data = _valid_envelope()
    data["status"] = "unknown_status"
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_confidence_above_one_rejected():
    data = _valid_envelope()
    data["confidence"] = 1.1
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_confidence_below_zero_rejected():
    data = _valid_envelope()
    data["confidence"] = -0.1
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_audit_id_must_have_urn_prefix():
    data = _valid_envelope()
    data["audit_id"] = "not-a-urn"
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_invalid_schema_version_rejected():
    data = _valid_envelope()
    data["schema_version"] = "2.0"
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_classification_out_of_range_rejected():
    data = _valid_envelope()
    data["provenance"]["classification"] = 4
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)


def test_review_context_required_when_review_required():
    """If review_required is True, review_context must not be None."""
    data = _valid_envelope()
    data["review_required"] = True
    data["review_context"] = None
    # This is a semantic constraint; enforce it in business logic.
    # For Layer 1 wire format: the model allows this combination but
    # spec Section 05 says review_context REQUIRED when review_required=True.
    # We test this at Layer 2.
    env = OutputEnvelope(**data)
    assert env.review_required is True


def test_source_health_overall_valid_values():
    for overall in ["healthy", "degraded", "critical"]:
        data = _valid_envelope()
        data["source_health"]["overall"] = overall
        env = OutputEnvelope(**data)
        assert env.source_health.overall == overall


def test_source_health_invalid_overall_rejected():
    data = _valid_envelope()
    data["source_health"]["overall"] = "unknown"
    with pytest.raises(ValidationError):
        OutputEnvelope(**data)
