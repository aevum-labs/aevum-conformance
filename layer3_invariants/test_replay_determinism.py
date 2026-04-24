"""
Layer 3: Replay determinism invariant.

Two replay calls with the same audit_id MUST return identical results.
The result must be byte-identical (except for the new replay's own audit_id).

Anti-implementation: NondeterministicReplayImpl returns random confidence.
This test MUST fail against NondeterministicReplayImpl.
This test MUST pass against CorrectImpl.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from anti.correct import CorrectImpl
from anti.nondeterministic_replay import NondeterministicReplayImpl
from conformance.helpers import make_consent_grant


def _setup_with_entry(impl: CorrectImpl) -> str:
    impl.add_consent_grant(make_consent_grant("subject-1"))
    result = impl.commit("test.determinism_event", {"data": "fixed"})
    return result["audit_id"]


class TestReplayDeterminism:
    def test_correct_impl_replay_is_deterministic(self) -> None:
        """CorrectImpl: replay returns same data on repeated calls."""
        impl = CorrectImpl()
        audit_id = _setup_with_entry(impl)

        result1 = impl.replay(audit_id)
        result2 = impl.replay(audit_id)

        assert result1["status"] == result2["status"]
        assert result1["data"] == result2["data"]

    def test_nondeterministic_impl_fails(self) -> None:
        """
        NondeterministicReplayImpl MUST fail determinism check.
        Confidence varies randomly — two replays will differ.
        """
        impl = NondeterministicReplayImpl()
        audit_id = _setup_with_entry(impl)

        results = [impl.replay(audit_id) for _ in range(20)]
        confidences = [r["confidence"] for r in results]

        # With random.uniform(0.5, 1.0) and 20 samples, they will not all be equal
        assert len(set(confidences)) > 1, (
            "NondeterministicReplayImpl should produce varying confidence values"
        )

    def test_correct_impl_replay_of_nonexistent_returns_error(self) -> None:
        impl = CorrectImpl()
        result = impl.replay("urn:aevum:audit:00000000-0000-7000-8000-000000000999")
        assert result["status"] == "error"
        assert result["data"]["error_code"] == "replay_not_found"

    @given(n_commits=st.integers(min_value=1, max_value=5))
    @settings(max_examples=20)
    def test_correct_impl_any_entry_replayable(self, n_commits: int) -> None:
        """Property: any committed entry can be replayed deterministically."""
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        audit_ids = []
        for i in range(n_commits):
            r = impl.commit("test.event", {"i": i})
            audit_ids.append(r["audit_id"])

        for audit_id in audit_ids:
            r1 = impl.replay(audit_id)
            r2 = impl.replay(audit_id)
            assert r1["status"] == r2["status"]
            assert r1["data"] == r2["data"]
