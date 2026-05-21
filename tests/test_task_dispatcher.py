from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.task_dispatcher import TaskDispatcher
from orchestrator.task_envelope import create_task_envelope


class TaskDispatcherTests(unittest.TestCase):
    def test_enqueue_claim_complete_writes_checkpoint_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            dispatcher = TaskDispatcher(run_dir=run_dir)
            envelope = create_task_envelope(
                source_type="user_request",
                source_id="user",
                project_id="control_layer",
                request_id="task-acquisition-test",
                task_id="task-1",
                mode="dry_run",
                approval_state="not_required",
                permission_state="passed",
                allowed_files=["runs/task-acquisition-hardening-001/out.md"],
            )

            queued = dispatcher.enqueue(envelope)
            claimed = dispatcher.claim("worker-1")
            duplicate = dispatcher.claim_envelope(envelope["task_envelope_id"], "worker-2")
            completed = dispatcher.complete(claimed["claim"]["claim_id"])

            task_dir = run_dir / "tasks" / "task-1"
            task_input_exists = (task_dir / "task_input.json").exists()
            executor_result_exists = (task_dir / "executor_result.json").exists()
            changed_snapshot_exists = (task_dir / "changed_files_snapshot.json").exists()
            audit_exists = (run_dir / "audit.jsonl").exists()

        self.assertTrue(queued["ok"])
        self.assertTrue(claimed["ok"])
        self.assertFalse(duplicate["ok"])
        self.assertTrue(completed["ok"])
        self.assertTrue(task_input_exists)
        self.assertTrue(executor_result_exists)
        self.assertTrue(changed_snapshot_exists)
        self.assertTrue(audit_exists)

    def test_pending_approval_cannot_enqueue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dispatcher = TaskDispatcher(run_dir=Path(tmp))
            envelope = create_task_envelope(
                source_type="approved_proposal",
                source_id="proposal",
                project_id="control_layer",
                request_id="task-acquisition-test",
                task_id="task-approval",
                mode="dry_run",
                approval_state="pending",
                permission_state="passed",
                allowed_files=["runs/task-acquisition-hardening-001/out.md"],
            )

            result = dispatcher.enqueue(envelope)

        self.assertFalse(result["ok"])
        self.assertEqual("blocked", result["decision"])


if __name__ == "__main__":
    unittest.main()
