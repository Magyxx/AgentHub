from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.task_intake import TaskIntakeService


class TaskIntakeTests(unittest.TestCase):
    def test_sources_normalize_into_dry_run_envelopes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            intake = TaskIntakeService(run_dir=Path(tmp))

            sources = intake.list_sources()
            envelopes = intake.normalize_all()
            validation = intake.validate()

        self.assertEqual(6, len(sources))
        self.assertEqual(6, len(envelopes))
        self.assertTrue(validation["ok"], validation["errors"])
        self.assertEqual({item["mode"] for item in envelopes}, {"dry_run"})
        self.assertIn("daily_research", {item["source_type"] for item in envelopes})

    def test_pending_workbench_action_is_blocked_at_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            intake = TaskIntakeService(run_dir=Path(tmp))

            envelope = intake.normalize("mock_workbench_manual_action")

        self.assertEqual("pending", envelope["approval_state"])
        self.assertEqual("blocked", envelope["queue_state"])


if __name__ == "__main__":
    unittest.main()
