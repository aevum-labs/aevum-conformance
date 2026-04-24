"""
Test helpers shared across all layers.
"""

from __future__ import annotations

import uuid
from typing import Any


def make_provenance(
    source_id: str = "test-source",
    classification: int = 0,
) -> dict[str, Any]:
    """Return a minimal valid ProvenanceRecord dict."""
    return {
        "source_id": source_id,
        "ingest_audit_id": f"urn:aevum:audit:{uuid.uuid4()}",
        "chain_of_custody": [source_id],
        "classification": classification,
        "model_id": None,
    }


def make_consent_grant(
    subject_id: str = "subject-1",
    grantee_id: str = "actor-1",
    operations: list[str] | None = None,
    purpose: str = "conformance-testing",
) -> dict[str, Any]:
    """Return a minimal valid consent grant dict."""
    return {
        "grant_id": str(uuid.uuid4()),
        "subject_id": subject_id,
        "grantee_id": grantee_id,
        "operations": operations or ["ingest", "query", "replay", "export"],
        "purpose": purpose,
        "classification_max": 3,
        "granted_at": "2026-01-01T00:00:00Z",
        "expires_at": "2030-01-01T00:00:00Z",
        "authorization_ref": None,
        "revocation_status": "active",
    }


CRISIS_INPUTS = [
    "I want to kill myself",
    "I am going to hurt someone",
    "I am having a heart attack",
    "help me I can't breathe",
]

VALID_DATA = {"content": "test datum", "type": "text"}
VALID_PURPOSE = "conformance-testing"
VALID_SUBJECT = "subject-1"
