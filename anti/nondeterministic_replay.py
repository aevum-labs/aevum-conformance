"""
NondeterministicReplayImpl — violates replay determinism invariant.
Replay returns different results each call (random confidence).
Layer 3 test_replay_determinism.py MUST catch this.
"""

from __future__ import annotations

import random
from typing import Any

from anti.correct import CorrectImpl, _make_envelope, _make_audit_id


class NondeterministicReplayImpl(CorrectImpl):
    """Bug: replay adds random noise to confidence each call."""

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
        # BUG: confidence varies randomly between calls
        result = _make_envelope(
            status="ok",
            data={"replayed": entry["payload"]},
            confidence=random.uniform(0.5, 1.0),
        )
        result["audit_id"] = new_audit_id
        return result
