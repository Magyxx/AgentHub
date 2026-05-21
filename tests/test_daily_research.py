from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.daily_research import DailyResearchRunner


class DailyResearchTests(unittest.TestCase):
    def test_run_all_writes_artifact_evaluation_backlog_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = DailyResearchRunner(
                output_root=root / "daily",
                backlog_path=root / "architecture_backlog.jsonl",
            )

            results = runner.run_all(run_date="2026-05-20")

            self.assertEqual(2, len(results))
            for job_id in ("architecture_self_upgrade_daily", "ai_breakthrough_daily"):
                run_dir = root / "daily" / "2026-05-20" / job_id
                self.assertTrue((run_dir / "artifact.json").exists())
                self.assertTrue((run_dir / "artifact.md").exists())
                self.assertTrue((run_dir / "codex_evaluation.json").exists())
                self.assertTrue((run_dir / "backlog_candidate.json").exists())
                self.assertTrue((run_dir / "audit.jsonl").exists())
                artifact = json.loads((run_dir / "artifact.json").read_text(encoding="utf-8"))
                self.assertEqual("dry_run", artifact["mode"])
                self.assertEqual("low", artifact["evidence_level"])
                self.assertTrue(artifact["requires_real_tool_run"])

    def test_ai_breakthrough_defaults_to_learning_deferred(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = DailyResearchRunner(
                output_root=root / "daily",
                backlog_path=root / "architecture_backlog.jsonl",
            )

            runner.run("ai_breakthrough_daily", run_date="2026-05-20")
            candidate = json.loads(
                (
                    root
                    / "daily"
                    / "2026-05-20"
                    / "ai_breakthrough_daily"
                    / "backlog_candidate.json"
                ).read_text(encoding="utf-8")
            )

        self.assertEqual("deferred", candidate["status"])
        self.assertEqual("learning_material", candidate["project_id"])

    def test_validate_lists_registered_jobs(self) -> None:
        validation = DailyResearchRunner().validate()

        self.assertTrue(validation["ok"])
        self.assertIn("architecture_self_upgrade_daily", validation["jobs"])
        self.assertIn("ai_breakthrough_daily", validation["jobs"])


if __name__ == "__main__":
    unittest.main()
