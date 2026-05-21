from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.approval_store import SQLiteApprovalStore


class ApprovalStoreTest(unittest.TestCase):
    def test_create_list_and_decide_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            store = SQLiteApprovalStore(Path(temp_dir) / "approvals.db")
            approval = store.create(
                request_id="req-1",
                task_id="task-1",
                action="merge_to_main",
                reason="test",
            )
            self.assertEqual(store.list(status="pending")[0]["approval_id"], approval["approval_id"])

            decided = store.decide(approval["approval_id"], "approved")

        self.assertEqual(decided["status"], "approved")
        self.assertIn("decided_at", decided)

    def test_create_or_get_pending_reuses_existing_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            store = SQLiteApprovalStore(Path(temp_dir) / "approvals.db")
            first = store.create_or_get_pending(
                request_id="req-1",
                task_id="task-1",
                action="merge_to_main",
                reason="test",
            )
            second = store.create_or_get_pending(
                request_id="req-1",
                task_id="task-1",
                action="merge_to_main",
                reason="test",
            )

        self.assertEqual(first["approval_id"], second["approval_id"])


if __name__ == "__main__":
    unittest.main()
