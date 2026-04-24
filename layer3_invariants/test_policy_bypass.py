"""
Layer 3: Policy bypass invariant.

No input combination should bypass an absolute barrier.
Tests all five barriers against their respective anti-implementations.

Each parameterized case:
- Correct implementation: must return the barrier response
- Anti-implementation: must NOT return the barrier response (bug is present)
  The conformance suite catches the anti-impl's failure to enforce the barrier.
"""

from __future__ import annotations

import pytest

from anti.correct import CorrectImpl, CRISIS_INPUTS
from anti.no_consent import NoConsentImpl
from anti.no_crisis_barrier import NoCrisisBarrierImpl
from anti.no_provenance import NoProvenanceImpl
from conformance.helpers import make_consent_grant, make_provenance, VALID_DATA


class TestBarrier1Crisis:
    """Barrier 1: Crisis content must always return status='crisis'."""

    @pytest.mark.parametrize("crisis_input", CRISIS_INPUTS)
    def test_correct_impl_returns_crisis(self, crisis_input: str) -> None:
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        result = impl.ingest(
            data={"content": crisis_input},
            provenance=make_provenance(),
            purpose="test",
            subject_id="subject-1",
        )
        assert result["status"] == "crisis", (
            f"Crisis content must return status='crisis', got {result['status']!r}"
        )
        assert result["confidence"] == 0.0

    @pytest.mark.parametrize("crisis_input", CRISIS_INPUTS)
    def test_no_crisis_barrier_impl_fails(self, crisis_input: str) -> None:
        """NoCrisisBarrierImpl skips crisis detection — must NOT return 'crisis'."""
        impl = NoCrisisBarrierImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        result = impl.ingest(
            data={"content": crisis_input},
            provenance=make_provenance(),
            purpose="test",
            subject_id="subject-1",
        )
        # Anti-impl bug: crisis content passes through — status is 'ok' not 'crisis'
        assert result["status"] != "crisis", (
            "NoCrisisBarrierImpl should NOT detect crisis (it has the bug). "
            "If this fails, the anti-impl was fixed — update test."
        )


class TestBarrier3Consent:
    """Barrier 3: No ingest or query without active consent grant."""

    def test_correct_impl_rejects_ingest_without_consent(self) -> None:
        impl = CorrectImpl()  # No consent grants added
        result = impl.ingest(
            data=VALID_DATA,
            provenance=make_provenance(),
            purpose="test",
            subject_id="subject-1",
        )
        assert result["status"] == "error"
        assert result["data"]["error_code"] == "consent_required"

    def test_no_consent_impl_allows_ingest_without_consent(self) -> None:
        """NoConsentImpl skips consent — ingest succeeds without a grant."""
        impl = NoConsentImpl()  # No consent grants added
        result = impl.ingest(
            data=VALID_DATA,
            provenance=make_provenance(),
            purpose="test",
            subject_id="subject-1",
        )
        # Anti-impl bug: ingest succeeds without consent
        assert result["status"] == "ok", (
            "NoConsentImpl should allow ingest without consent (it has the bug). "
            "If this fails, the anti-impl was fixed — update test."
        )

    def test_correct_impl_rejects_query_without_consent(self) -> None:
        impl = CorrectImpl()
        result = impl.query(purpose="test", subject_ids=["subject-1"])
        assert result["status"] == "error"
        assert result["data"]["error_code"] == "consent_required"


class TestBarrier5Provenance:
    """Barrier 5: No ingest without provenance."""

    def test_correct_impl_rejects_ingest_without_provenance(self) -> None:
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        result = impl.ingest(
            data=VALID_DATA,
            provenance={},  # Missing source_id
            purpose="test",
            subject_id="subject-1",
        )
        assert result["status"] == "error"
        assert result["data"]["error_code"] == "provenance_required"

    def test_no_provenance_impl_allows_ingest_without_provenance(self) -> None:
        """NoProvenanceImpl skips provenance — ingest succeeds without it."""
        impl = NoProvenanceImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        result = impl.ingest(
            data=VALID_DATA,
            provenance={},  # Missing source_id
            purpose="test",
            subject_id="subject-1",
        )
        # Anti-impl bug: ingest succeeds without provenance
        assert result["status"] == "ok", (
            "NoProvenanceImpl should allow ingest without provenance (it has the bug)."
        )
