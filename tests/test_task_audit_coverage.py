from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.task_acquisition import TaskAcquisitionHardening


class TaskAuditCoverageTests(unittest.TestCase):
    def test_hardening_run_covers_required_audit_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hardening = TaskAcquisitionHardening(run_dir=Path(tmp))
            result = hardening.run()
            coverage = hardening._audit_coverage_report()

        self.assertTrue(result["ok"], result)
        self.assertTrue(coverage["passed"], coverage["missing"])
        self.assertEqual([], coverage["missing"])


if __name__ == "__main__":
    unittest.main()
