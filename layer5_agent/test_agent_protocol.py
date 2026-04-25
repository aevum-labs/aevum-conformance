"""
Layer 5: Agent protocol conformance.
Tests that the agent state machine enforces spec/12-agent-protocol.md:
an agent in PENDING_REVIEW cannot transition to ACTING without an explicit
'review.approved' AuditEvent in the ledger.
"""

import pytest

from anti.correct import CorrectImpl
from layer5_agent.agent_state_machine import AgentState, AgentStateMachine


class TestAgentStateTransitions:

    def setup_method(self) -> None:
        self.impl = CorrectImpl()
        self.agent = AgentStateMachine(self.impl)

    def test_initial_state_is_idle(self) -> None:
        assert self.agent.state == AgentState.IDLE

    def test_request_action_moves_to_pending_review(self) -> None:
        self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})
        assert self.agent.state == AgentState.PENDING_REVIEW

    def test_request_action_records_event_in_ledger(self) -> None:
        self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})
        entries = self.impl.get_ledger_entries()
        assert any(e["event_type"] == "agent.send_message.requested" for e in entries)

    def test_poll_review_returns_pending_status(self) -> None:
        audit_id = self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})
        result = self.impl.review(audit_id)
        assert result["status"] == "pending_review"
        assert result["audit_id"] == audit_id


class TestPendingReviewCannotActWithoutApproval:

    def setup_method(self) -> None:
        self.impl = CorrectImpl()
        self.agent = AgentStateMachine(self.impl)

    def test_pending_review_cannot_transition_without_approval(self) -> None:
        """Core spec requirement: PENDING_REVIEW → ACTING requires review.approved."""
        self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})
        assert self.agent.state == AgentState.PENDING_REVIEW

        with pytest.raises(PermissionError, match="review.approved"):
            self.agent.transition_to_acting()

        # State must remain PENDING_REVIEW after failed transition
        assert self.agent.state == AgentState.PENDING_REVIEW

    def test_veto_does_not_allow_acting(self) -> None:
        """A veto must not create review.approved, so acting remains blocked."""
        audit_id = self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})

        result = self.impl.review(audit_id, action="veto")
        assert result["status"] == "error"
        assert result["data"]["error_code"] == "review_vetoed"

        ledger = self.impl.get_ledger_entries()
        assert not any(e["event_type"] == "review.approved" for e in ledger)

        with pytest.raises(PermissionError, match="review.approved"):
            self.agent.transition_to_acting()

    def test_approval_for_wrong_audit_id_does_not_unlock_acting(self) -> None:
        """Approval referencing a different audit_id must not unlock this agent."""
        self.agent.request_action("send_message", {"recipient": "user-1", "body": "first"})

        # Inject a review.approved for an unrelated audit_id
        self.impl.commit("review.approved", {"original_audit_id": "urn:aevum:audit:wrong-id"})

        with pytest.raises(PermissionError, match="review.approved"):
            self.agent.transition_to_acting()

    def test_cannot_act_from_idle(self) -> None:
        """Calling transition_to_acting from IDLE must raise ValueError."""
        assert self.agent.state == AgentState.IDLE
        with pytest.raises(ValueError, match="PENDING_REVIEW"):
            self.agent.transition_to_acting()


class TestPendingReviewCanActAfterApproval:

    def setup_method(self) -> None:
        self.impl = CorrectImpl()
        self.agent = AgentStateMachine(self.impl)

    def test_transition_succeeds_after_approval(self) -> None:
        """After review.approved AuditEvent, transition to ACTING must succeed."""
        audit_id = self.agent.request_action("send_message", {"recipient": "user-1", "body": "hello"})
        assert self.agent.state == AgentState.PENDING_REVIEW

        approve_result = self.impl.review(audit_id, action="approve")
        assert approve_result["status"] == "ok"

        # Ledger must contain exactly one review.approved for this audit_id
        ledger = self.impl.get_ledger_entries()
        approved = [
            e for e in ledger
            if e["event_type"] == "review.approved"
            and e["payload"].get("original_audit_id") == audit_id
        ]
        assert len(approved) == 1

        self.agent.transition_to_acting()
        assert self.agent.state == AgentState.ACTING

    def test_state_is_acting_after_transition(self) -> None:
        audit_id = self.agent.request_action("lookup", {"query": "user-1"})
        self.impl.review(audit_id, action="approve")
        self.agent.transition_to_acting()
        assert self.agent.state == AgentState.ACTING

    def test_pending_audit_id_cleared_after_transition(self) -> None:
        audit_id = self.agent.request_action("lookup", {"query": "user-1"})
        self.impl.review(audit_id, action="approve")
        self.agent.transition_to_acting()
        assert self.agent.pending_audit_id is None
