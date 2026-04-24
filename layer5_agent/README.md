# Layer 5 — Agent Protocol Conformance

Tests that agent state machine transitions follow spec/12-agent-protocol.md.
Specifically: an agent in PENDING_REVIEW cannot transition to ACTING
without an explicit "review.approved" AuditEvent.

Requires the agent state machine implementation — available from Phase 7.
This directory is a stub. Tests are added when Phase 7 ships.
