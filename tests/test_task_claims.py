from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from orchestrator.task_claims import is_claim_expired
from orchestrator.task_dispatcher import TaskDispatcher
from orchestrator.task_envelope import create_task_envelope


class TaskClaimsTests(unittest.TestCase):
    def test_claim_expiry_allows_reclaim(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dispatcher = TaskDispatcher(run_dir=Path(tmp))
            envelope = create_task_envelope(
                source_type="user_request",
                source_id="user",
                project_id="control_layer",
                request_id="task-acquisition-test",
                task_id="task-expire",
                mode="dry_run",
                approval_state="not_required",
                permission_state="passed",
                allowed_files=["runs/task-acquisition-hardening-001/out.md"],
            )
            dispatcher.enqueue(envelope)
            claim = dispatcher.claim_envelope(envelope["task_envelope_id"], "worker-1")
            claim_id = claim["claim"]["claim_id"]
            expired_at = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
            dispatcher.state["claims"][claim_id]["expires_at"] = expired_at
            dispatcher.state["envelopes"][envelope["task_envelope_id"]]["claim_expires_at"] = expired_at
            dispatcher._save_state()

            expired = dispatcher.expire_claims()
            reclaimed = dispatcher.claim_envelope(envelope["task_envelope_id"], "worker-2")

        self.assertTrue(is_claim_expired(expired_at))
        self.assertEqual(1, len(expired))
        self.assertTrue(reclaimed["ok"])


if __name__ == "__main__":
    unittest.main()
