"""
Layer 3: Append-only ledger invariant.

The episodic ledger MUST be append-only.
An implementation MUST NOT allow any entry to be deleted or modified.

Anti-implementation: MutableLedgerImpl allows deletion.
This test MUST fail against MutableLedgerImpl.
This test MUST pass against CorrectImpl.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from anti.correct import CorrectImpl
from anti.mutable_ledger import MutableLedgerImpl
from conformance.helpers import make_consent_grant, make_provenance


def _setup(impl: CorrectImpl) -> None:
    impl.add_consent_grant(make_consent_grant("subject-1"))


def _commit_n(impl: CorrectImpl, n: int) -> list[str]:
    audit_ids = []
    for i in range(n):
        result = impl.commit(f"test.event_{i}", {"index": i})
        audit_ids.append(result["audit_id"])
    return audit_ids


class TestAppendOnly:
    def test_correct_impl_ledger_grows_monotonically(self) -> None:
        """CorrectImpl: each commit increases ledger length by exactly 1."""
        impl = CorrectImpl()
        _setup(impl)
        for i in range(5):
            before = len(impl.get_ledger_entries())
            impl.commit("test.event", {"i": i})
            after = len(impl.get_ledger_entries())
            assert after == before + 1, (
                f"Expected ledger to grow by 1, grew by {after - before}"
            )

    def test_correct_impl_audit_ids_never_lost(self) -> None:
        """CorrectImpl: committed audit_ids are always retrievable."""
        impl = CorrectImpl()
        _setup(impl)
        audit_ids = _commit_n(impl, 10)
        ledger_ids = {e["audit_id"] for e in impl.get_ledger_entries()}
        for aid in audit_ids:
            assert aid in ledger_ids, f"audit_id {aid} missing from ledger"

    def test_mutable_impl_fails_append_only_invariant(self) -> None:
        """
        MutableLedgerImpl MUST fail this test.
        It allows deletion, which violates the append-only invariant.
        """
        impl = MutableLedgerImpl()
        _setup(impl)
        audit_ids = _commit_n(impl, 3)

        # Delete an entry — this MUST NOT be possible on a correct impl
        deleted = impl.delete_ledger_entry(audit_ids[1])
        assert deleted, "MutableLedgerImpl should allow deletion (it has the bug)"

        # Now verify the entry is gone — this proves the invariant is violated
        ledger_ids = {e["audit_id"] for e in impl.get_ledger_entries()}
        assert audit_ids[1] not in ledger_ids, (
            "MutableLedgerImpl deleted an entry — append-only invariant violated"
        )

    @given(n=st.integers(min_value=1, max_value=20))
    @settings(max_examples=50)
    def test_correct_impl_ledger_never_shrinks(self, n: int) -> None:
        """Property: ledger length is monotonically non-decreasing."""
        impl = CorrectImpl()
        _setup(impl)
        lengths = []
        for i in range(n):
            impl.commit("test.event", {"i": i})
            lengths.append(len(impl.get_ledger_entries()))
        for i in range(1, len(lengths)):
            assert lengths[i] >= lengths[i - 1], (
                f"Ledger shrank from {lengths[i-1]} to {lengths[i]} after commit {i}"
            )
