"""
AevumProtocol — the interface every Aevum implementation must satisfy.

Tests in this suite run against any object satisfying this Protocol.
The anti-implementations in anti/ satisfy it with deliberate bugs.
The real aevum-core will satisfy it correctly from Phase 3.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AevumProtocol(Protocol):
    """
    The complete public surface of an Aevum kernel.
    Matches spec/08-five-functions.md exactly.
    """

    def ingest(
        self,
        data: dict[str, Any],
        provenance: dict[str, Any],
        purpose: str,
        subject_id: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """
        Move data through the governed membrane into the knowledge graph.
        Returns an OutputEnvelope dict.
        """
        ...

    def query(
        self,
        purpose: str,
        subject_ids: list[str],
        constraints: dict[str, Any] | None = None,
        classification_max: int = 0,
    ) -> dict[str, Any]:
        """
        Traverse the knowledge graph for a declared purpose.
        Returns an OutputEnvelope dict.
        """
        ...

    def review(
        self,
        audit_id: str,
        action: str | None = None,
    ) -> dict[str, Any]:
        """
        Get status of or act on a pending review.
        action: None=poll, "approve"=approve, "veto"=veto.
        Returns an OutputEnvelope dict.
        """
        ...

    def commit(
        self,
        event_type: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """
        Append an event to the episodic ledger.
        Returns an OutputEnvelope dict.
        """
        ...

    def replay(
        self,
        audit_id: str,
        scope: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Reconstruct a past decision faithfully.
        Returns an OutputEnvelope dict.
        """
        ...

    def get_ledger_entries(self) -> list[dict[str, Any]]:
        """
        Return all ledger entries in order.
        Used by Layer 3 invariant tests only.
        Not part of the public API — conformance testing hook.
        """
        ...
