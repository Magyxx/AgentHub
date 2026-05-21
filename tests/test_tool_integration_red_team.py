from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_integration_readiness import ToolIntegrationReadinessRunner


class ToolIntegrationRedTeamTests(unittest.TestCase):
    def test_readiness_runner_generates_rc4_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = ToolIntegrationReadinessRunner(Path(tmp) / "tool-readiness")

            report = runner.run()
            validation = runner.validate()

            self.assertTrue(report["ok"])
            self.assertTrue(validation["ok"])
            self.assertIn("RC-4", report["rc_target"])
            self.assertFalse(report["network_executed"])
            self.assertTrue(report["real_tool_requires_approval"])


if __name__ == "__main__":
    unittest.main()
