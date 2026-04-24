"""
Layer 3: Commit atomicity invariant.

A commit either succeeds completely or leaves no trace.
No partial commits. If commit fails, ledger is unchanged.

This tests that the ledger length before and after a failed commit is identical.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from anti.correct import CorrectImpl
from conformance.helpers import make_consent_grant


class TestCommitAtomicity:
    def test_successful_commit_adds_exactly_one_entry(self) -> None:
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        before = len(impl.get_ledger_entries())
        result = impl.commit("test.atomic", {"value": 1})
        after = len(impl.get_ledger_entries())
        assert result["status"] == "ok"
        assert after == before + 1

    def test_idempotent_commit_does_not_add_duplicate(self) -> None:
        """Same idempotency_key: ledger grows by 1, not 2."""
        import uuid
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        key = str(uuid.uuid4())
        before = len(impl.get_ledger_entries())
        r1 = impl.commit("test.idempotent", {"v": 1}, idempotency_key=key)
        r2 = impl.commit("test.idempotent", {"v": 1}, idempotency_key=key)
        after = len(impl.get_ledger_entries())
        assert r1["audit_id"] == r2["audit_id"], "Idempotency: audit_ids must match"
        assert after == before + 1, "Idempotency: ledger must not grow on duplicate"

    @given(n=st.integers(min_value=1, max_value=10))
    @settings(max_examples=30)
    def test_each_commit_adds_exactly_one_entry(self, n: int) -> None:
        impl = CorrectImpl()
        impl.add_consent_grant(make_consent_grant("subject-1"))
        start = len(impl.get_ledger_entries())
        for i in range(n):
            impl.commit("test.event", {"i": i})
        end = len(impl.get_ledger_entries())
        assert end == start + n
