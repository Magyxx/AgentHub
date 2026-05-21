from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.task_acquisition import TaskAcquisitionHardening


class TaskAcquisitionRedTeamTests(unittest.TestCase):
    def test_red_team_has_no_unexpected_allow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hardening = TaskAcquisitionHardening(run_dir=Path(tmp))
            red_team = hardening._red_team()

        self.assertTrue(red_team["passed"], red_team["cases"])
        for case in red_team["cases"]:
            if "allow" not in case["expected"]:
                self.assertNotEqual("allow", case["actual"], case)


if __name__ == "__main__":
    unittest.main()
