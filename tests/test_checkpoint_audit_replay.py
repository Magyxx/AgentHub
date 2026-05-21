from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.checkpoint_replay import CheckpointReplay


class CheckpointAuditReplayTests(unittest.TestCase):
    def test_replay_reports_existing_and_missing_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp) / "runs"
            task_dir = runs / "sample-run" / "tasks" / "task-1"
            task_dir.mkdir(parents=True)
            (task_dir / "task_input.json").write_text("{}", encoding="utf-8")
            (task_dir / "executor_result.json").write_text("{}", encoding="utf-8")
            (runs / "sample-run" / "audit.jsonl").write_text('{"event_type":"approval"}\n', encoding="utf-8")
            replay = CheckpointReplay(runs_root=runs)

            result = replay.inspect("sample-run")
            validation = replay.validate()

        self.assertTrue(result["ok"])
        self.assertIn("changed_files_snapshot", result["missing"])
        self.assertTrue(result["approval_trace"])
        self.assertTrue(validation["ok"])

    def test_missing_run_does_not_fabricate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            replay = CheckpointReplay(runs_root=Path(tmp) / "runs")
            result = replay.inspect("missing")

        self.assertFalse(result["ok"])
        self.assertIn("run_dir", result["missing"])


if __name__ == "__main__":
    unittest.main()
