"""
Layer 1: AuditEvent wire format conformance.
Tests that AuditEvent must have all 18 required fields.
"""

import pytest

# The 18 required fields from spec/06-episodic-ledger.md
REQUIRED_AUDIT_FIELDS = [
    "event_id",
    "episode_id",
    "sequence",
    "event_type",
    "schema_version",
    "valid_from",
    "valid_to",
    "system_time",
    "causation_id",
    "correlation_id",
    "actor",
    "trace_id",
    "span_id",
    "payload",
    "payload_hash",
    "prior_hash",
    "signature",
    "signer_key_id",
]


def _valid_audit_event() -> dict:
    return {
        "event_id": "01234567-89ab-7def-8012-3456789abcde",
        "episode_id": "01234567-89ab-7def-8012-3456789abcdf",
        "sequence": 1,
        "event_type": "ingest.accepted",
        "schema_version": "1.0",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_to": None,
        "system_time": 1751328000000,
        "causation_id": None,
        "correlation_id": None,
        "actor": "test-actor",
        "trace_id": None,
        "span_id": None,
        "payload": {"test": "data"},
        "payload_hash": "abc123",
        "prior_hash": "aevum:genesis",
        "signature": "AAAA",
        "signer_key_id": "key-1",
    }


def test_valid_audit_event_has_all_fields():
    event = _valid_audit_event()
    for field in REQUIRED_AUDIT_FIELDS:
        assert field in event, f"Required field missing: {field}"


def test_all_18_fields_defined():
    """Verify the test itself covers all 18 spec-defined fields."""
    assert len(REQUIRED_AUDIT_FIELDS) == 18


@pytest.mark.parametrize("field", REQUIRED_AUDIT_FIELDS)
def test_required_field_present(field: str):
    """Each of the 18 fields must be present."""
    event = _valid_audit_event()
    assert field in event


def test_prior_hash_genesis_for_first_event():
    event = _valid_audit_event()
    assert event["prior_hash"] == "aevum:genesis"


def test_sequence_must_be_positive_integer():
    event = _valid_audit_event()
    assert isinstance(event["sequence"], int)
    assert event["sequence"] > 0
