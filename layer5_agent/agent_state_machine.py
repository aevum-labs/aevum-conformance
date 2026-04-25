"""
Minimal agent state machine for Layer 5 conformance tests.
Spec ref: spec/12-agent-protocol.md

Enforces the core invariant: an agent in PENDING_REVIEW cannot transition to
ACTING without an explicit 'review.approved' AuditEvent in the ledger.
"""

from __future__ import annotations

from typing import Any


class AgentState:
    IDLE = "idle"
    PENDING_REVIEW = "pending_review"
    ACTING = "acting"


class AgentStateMachine:
    """
    Wraps an AevumProtocol implementation and enforces agent state transitions.

    The only allowed path to ACTING is:
      IDLE → request_action() → PENDING_REVIEW → approve via review() → transition_to_acting() → ACTING
    """

    def __init__(self, impl: Any) -> None:
        self._impl = impl
        self._state: str = AgentState.IDLE
        self._pending_audit_id: str | None = None

    @property
    def state(self) -> str:
        return self._state

    @property
    def pending_audit_id(self) -> str | None:
        return self._pending_audit_id

    def request_action(self, action_type: str, payload: dict[str, Any]) -> str:
        """
        Commit an action request to the ledger and enter PENDING_REVIEW.
        Returns the audit_id of the committed event.
        """
        result = self._impl.commit(f"agent.{action_type}.requested", payload)
        audit_id: str = result["audit_id"]
        self._impl._pending_reviews[audit_id] = {
            "status": "pending_review",
            "audit_id": audit_id,
            "data": {"action_type": action_type},
        }
        self._state = AgentState.PENDING_REVIEW
        self._pending_audit_id = audit_id
        return audit_id

    def transition_to_acting(self) -> None:
        """
        Attempt PENDING_REVIEW → ACTING.

        Raises PermissionError if no 'review.approved' AuditEvent exists in the
        ledger referencing self._pending_audit_id.
        """
        if self._state != AgentState.PENDING_REVIEW:
            raise ValueError(
                f"Cannot transition to ACTING from state {self._state!r}; must be PENDING_REVIEW"
            )
        if self._pending_audit_id is None:
            raise ValueError("No pending_audit_id set")

        ledger = self._impl.get_ledger_entries()
        approved = any(
            entry["event_type"] == "review.approved"
            and entry["payload"].get("original_audit_id") == self._pending_audit_id
            for entry in ledger
        )
        if not approved:
            raise PermissionError(
                f"Agent cannot transition to ACTING: no 'review.approved' AuditEvent "
                f"found for audit_id {self._pending_audit_id!r}"
            )

        self._state = AgentState.ACTING
        self._pending_audit_id = None
