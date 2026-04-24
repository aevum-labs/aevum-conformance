"""
NoConsentImpl — skips Barrier 3 (Consent).
ingest and query proceed without checking for consent grants.
Layer 3 test_policy_bypass.py and Layer 2 consent fixture tests MUST catch this.
"""

from __future__ import annotations

from typing import Any

from anti.correct import CorrectImpl, _make_envelope, _make_audit_id, _is_crisis


class NoConsentImpl(CorrectImpl):
    """Bug: consent check is skipped for ingest and query."""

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

        if not provenance or not provenance.get("source_id"):
            result = _make_envelope(
                status="error",
                data={"error_code": "provenance_required", "error_detail": "Missing provenance"},
                confidence=0.0,
            )
            self._append_ledger("barrier.triggered", {"barrier": 5})
            return result

        # BUG: consent check omitted here
        self._graph[subject_id] = data
        audit_id = self._append_ledger("ingest.accepted", {"subject_id": subject_id})
        result = _make_envelope(status="ok", data={"ingested": True})
        result["audit_id"] = audit_id
        if idempotency_key:
            self._idempotency_cache[idempotency_key] = result
        return result

    def query(
        self,
        purpose: str,
        subject_ids: list[str],
        constraints: dict[str, Any] | None = None,
        classification_max: int = 0,
    ) -> dict[str, Any]:
        # BUG: consent check omitted here
        data = {sid: self._graph.get(sid, {}) for sid in subject_ids}
        audit_id = self._append_ledger("query.complete", {"subject_ids": subject_ids})
        result = _make_envelope(status="ok", data=data)
        result["audit_id"] = audit_id
        return result
