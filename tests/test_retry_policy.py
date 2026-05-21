from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.task_dispatcher import TaskDispatcher
from orchestrator.task_envelope import create_task_envelope


class RetryPolicyTests(unittest.TestCase):
    def test_retry_stops_at_max_retries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dispatcher = TaskDispatcher(run_dir=Path(tmp))
            envelope = create_task_envelope(
                source_type="retry",
                source_id="retry",
                project_id="control_layer",
                request_id="task-acquisition-test",
                task_id="task-retry",
                mode="dry_run",
                approval_state="not_required",
                permission_state="passed",
                allowed_files=["runs/task-acquisition-hardening-001/out.md"],
                max_retries=1,
            )
            dispatcher.enqueue(envelope)
            claim = dispatcher.claim_envelope(envelope["task_envelope_id"], "worker")
            first_fail = dispatcher.fail(claim["claim"]["claim_id"])
            claim2 = dispatcher.claim_envelope(envelope["task_envelope_id"], "worker")
            second_fail = dispatcher.fail(claim2["claim"]["claim_id"])

        self.assertEqual("retry_scheduled", first_fail["decision"])
        self.assertEqual("failed_max_retries", second_fail["decision"])
        self.assertEqual("failed", second_fail["envelope"]["queue_state"])


if __name__ == "__main__":
    unittest.main()
