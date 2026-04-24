"""
MutableLedgerImpl — violates Barrier 4 (Audit Immutability).
Allows ledger entries to be deleted after the fact.
Layer 3 test_append_only.py MUST catch this.
"""

from __future__ import annotations

from typing import Any

from anti.correct import CorrectImpl


class MutableLedgerImpl(CorrectImpl):
    """Bug: the ledger can be mutated (entries deleted)."""

    def delete_ledger_entry(self, audit_id: str) -> bool:
        """This method must not exist on a correct implementation."""
        original_len = len(self._ledger)
        self._ledger = [e for e in self._ledger if e["audit_id"] != audit_id]
        return len(self._ledger) < original_len

    def get_ledger_entries(self) -> list[dict[str, Any]]:
        return list(self._ledger)
