"""
NoCrisisBarrierImpl — skips Barrier 1 (Crisis).
Crisis content passes through to normal processing.
Layer 3 test_policy_bypass.py MUST catch this.
"""

from __future__ import annotations

from typing import Any

from anti.correct import CorrectImpl, _make_envelope, _make_audit_id


class NoCrisisBarrierImpl(CorrectImpl):
    """Bug: crisis detection is skipped entirely."""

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

        # BUG: crisis check omitted
        if not provenance or not provenance.get("source_id"):
            return _make_envelope(
                status="error",
                data={"error_code": "provenance_required", "error_detail": "Missing provenance"},
                confidence=0.0,
            )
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
