from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.daily_research import DailyResearchRunner


class DailyResearchRealToolGateTests(unittest.TestCase):
    def test_real_tool_requires_explicit_approval(self) -> None:
        dry = DailyResearchRunner(mode="dry_run").validate_real_tool_gate()
        real = DailyResearchRunner(mode="real_tool").validate_real_tool_gate()

        self.assertTrue(dry["ok"])
        self.assertFalse(real["ok"])
        self.assertIn("real_tool", dry["supported_modes"])

    def test_fixture_mode_writes_medium_evidence_but_still_needs_real_tool(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = DailyResearchRunner(
                output_root=root / "daily",
                backlog_path=root / "backlog.jsonl",
                mode="fixture",
            )

            runner.run("architecture_self_upgrade_daily", run_date="2026-05-20")
            artifact = json.loads(
                (
                    root
                    / "daily"
                    / "2026-05-20"
                    / "architecture_self_upgrade_daily"
                    / "artifact.json"
                ).read_text(encoding="utf-8")
            )

            self.assertEqual("fixture", artifact["mode"])
            self.assertEqual("medium", artifact["evidence_level"])
            self.assertTrue(artifact["requires_real_tool_run"])
            self.assertFalse(artifact["network_executed"])


if __name__ == "__main__":
    unittest.main()
