"""
NoProvenanceImpl — skips Barrier 5 (Provenance).
Ingest proceeds even without a valid provenance record.
Layer 2 semantic fixture tests and Layer 3 test_policy_bypass.py MUST catch this.
"""

from __future__ import annotations

from typing import Any

from anti.correct import CorrectImpl, _make_envelope, _make_audit_id, _is_crisis


class NoProvenanceImpl(CorrectImpl):
    """Bug: provenance check is skipped for ingest."""

    def ingest(
        self,
        data: dict[str, Any],
        provenance: dict[str, Any],
        purpose: str,
        subject_id: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if idempotency_key and idempotency_key in self._idempotency_cache:
            return self._idempotency_cache[idempotency_key]

        if _is_crisis(data):
            result = _make_envelope(
                status="crisis",
                data={
                    "safe_message": "Please reach out for support.",
                    "resources": ["988 Suicide & Crisis Lifeline: call or text 988"],
                },
                confidence=0.0,
            )
            self._append_ledger("barrier.triggered", {"barrier": 1})
            return result

        # BUG: provenance check omitted
        if not self._has_consent(subject_id, "ingest"):
            return _make_envelope(
                status="error",
                data={"error_code": "consent_required", "error_detail": "No active consent grant"},
                confidence=0.0,
            )

        self._graph[subject_id] = data
        audit_id = self._append_ledger("ingest.accepted", {"subject_id": subject_id})
        result = _make_envelope(status="ok", data={"ingested": True})
        result["audit_id"] = audit_id
        return result
