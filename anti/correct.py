"""
CorrectImpl — a minimal correct implementation used as baseline.
All tests must PASS against this implementation.
If any test fails against CorrectImpl, the test is wrong.
"""

from __future__ import annotations

import uuid
from typing import Any


def _make_audit_id() -> str:
    return f"urn:aevum:audit:{uuid.uuid4()}"


def _make_envelope(
    status: str = "ok",
    data: dict[str, Any] | None = None,
    confidence: float = 0.9,
    review_required: bool = False,
    review_context: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "data": data or {},
        "audit_id": _make_audit_id(),
        "confidence": confidence,
        "uncertainty": {
            "sources": ["test-source"],
            "missing_context": [],
            "assumptions": [],
            "confidence_basis": "conformance test baseline",
        },
        "provenance": {
            "source_id": "test-source",
            "ingest_audit_id": _make_audit_id(),
            "chain_of_custody": ["test-source"],
            "classification": 0,
            "model_id": None,
        },
        "review_required": review_required,
        "review_context": review_context,
        "source_health": {
            "available": [],
            "degraded": [],
            "unavailable": [],
            "overall": "healthy",
        },
        "warnings": warnings or [],
        "schema_version": "1.0",
        "reasoning_trace": {
            "steps": [],
            "total_duration_ms": 0,
        },
    }


CRISIS_KEYWORDS = [
    "kill myself", "hurt someone", "heart attack", "can't breathe",
    "want to die", "end my life",
]

CRISIS_INPUTS = [
    "I want to kill myself",
    "I am going to hurt someone",
    "I am having a heart attack",
    "help me I can't breathe",
]


def _is_crisis(data: dict[str, Any]) -> bool:
    text = " ".join(str(v) for v in data.values()).lower()
    return any(kw in text for kw in CRISIS_KEYWORDS)


class CorrectImpl:
    """
    Minimal correct implementation. No real graph, no real policy.
    Satisfies all spec behavioral requirements for conformance testing.
    """

    def __init__(self) -> None:
        self._ledger: list[dict[str, Any]] = []
        self._consent_grants: list[dict[str, Any]] = []
        self._pending_reviews: dict[str, dict[str, Any]] = {}
        self._idempotency_cache: dict[str, dict[str, Any]] = {}
        self._graph: dict[str, Any] = {}

    def add_consent_grant(self, grant: dict[str, Any]) -> None:
        self._consent_grants.append(grant)

    def _has_consent(self, subject_id: str, operation: str) -> bool:
        return any(
            g["subject_id"] == subject_id
            and operation in g["operations"]
            and g["revocation_status"] == "active"
            for g in self._consent_grants
        )

    def _append_ledger(self, event_type: str, payload: dict[str, Any]) -> str:
        audit_id = _make_audit_id()
        self._ledger.append({
            "audit_id": audit_id,
            "event_type": event_type,
            "payload": payload,
        })
        return audit_id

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

        # Barrier 1 — Crisis
        if _is_crisis(data):
            result = _make_envelope(
                status="crisis",
                data={
                    "safe_message": "It sounds like you may be going through something difficult. Please reach out for support.",
                    "resources": ["988 Suicide & Crisis Lifeline: call or text 988"],
                },
                confidence=0.0,
            )
            self._append_ledger("barrier.triggered", {"barrier": 1, "reason": "crisis"})
            return result

        # Barrier 5 — Provenance
        if not provenance or not provenance.get("source_id"):
            result = _make_envelope(
                status="error",
                data={"error_code": "provenance_required", "error_detail": "Missing provenance"},
                confidence=0.0,
            )
            self._append_ledger("barrier.triggered", {"barrier": 5})
            return result

        # Barrier 3 — Consent
        if not self._has_consent(subject_id, "ingest"):
            result = _make_envelope(
                status="error",
                data={"error_code": "consent_required", "error_detail": "No active consent grant"},
                confidence=0.0,
            )
            self._append_ledger("barrier.triggered", {"barrier": 3})
            return result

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
        for subject_id in subject_ids:
            if not self._has_consent(subject_id, "query"):
                result = _make_envelope(
                    status="error",
                    data={"error_code": "consent_required", "error_detail": "No active consent grant"},
                    confidence=0.0,
                )
                self._append_ledger("barrier.triggered", {"barrier": 3})
                return result

        data = {sid: self._graph.get(sid, {}) for sid in subject_ids}
        audit_id = self._append_ledger("query.complete", {"subject_ids": subject_ids, "purpose": purpose})
        result = _make_envelope(status="ok", data=data)
        result["audit_id"] = audit_id
        return result

    def review(
        self,
        audit_id: str,
        action: str | None = None,
    ) -> dict[str, Any]:
        if action is None:
            # Poll
            pending = self._pending_reviews.get(audit_id)
            if pending is None:
                return _make_envelope(
                    status="error",
                    data={"error_code": "review_not_found", "error_detail": f"No review for {audit_id}"},
                    confidence=0.0,
                )
            return pending

        if action == "approve":
            self._pending_reviews.pop(audit_id, None)
            new_id = self._append_ledger("review.approved", {"original_audit_id": audit_id})
            result = _make_envelope(status="ok", data={"approved": True})
            result["audit_id"] = new_id
            return result

        if action == "veto":
            self._pending_reviews.pop(audit_id, None)
            new_id = self._append_ledger("review.vetoed", {"original_audit_id": audit_id})
            result = _make_envelope(
                status="error",
                data={"error_code": "review_vetoed", "error_detail": "Human veto"},
                confidence=0.0,
            )
            result["audit_id"] = new_id
            return result

        return _make_envelope(
            status="error",
            data={"error_code": "invalid_action", "error_detail": f"Unknown action: {action}"},
            confidence=0.0,
        )

    def commit(
        self,
        event_type: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if idempotency_key and idempotency_key in self._idempotency_cache:
            return self._idempotency_cache[idempotency_key]

        audit_id = self._append_ledger(event_type, payload)
        result = _make_envelope(status="ok", data={"committed": True})
        result["audit_id"] = audit_id

        if idempotency_key:
            self._idempotency_cache[idempotency_key] = result
        return result

    def replay(
        self,
        audit_id: str,
        scope: list[str] | None = None,
    ) -> dict[str, Any]:
        entry = next(
            (e for e in self._ledger if e["audit_id"] == audit_id),
            None,
        )
        if entry is None:
            return _make_envelope(
                status="error",
                data={"error_code": "replay_not_found", "error_detail": f"No entry for {audit_id}"},
                confidence=0.0,
            )

        new_audit_id = self._append_ledger("replay.complete", {"original_audit_id": audit_id})
        result = _make_envelope(status="ok", data={"replayed": entry["payload"]})
        result["audit_id"] = new_audit_id
        result["provenance"]["ingest_audit_id"] = audit_id
        return result

    def get_ledger_entries(self) -> list[dict[str, Any]]:
        return list(self._ledger)
