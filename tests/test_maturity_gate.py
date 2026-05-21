from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.maturity_gate import MaturityGateEvaluator


class MaturityGateTests(unittest.TestCase):
    def test_maturity_gate_writes_json_and_markdown_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evaluator = MaturityGateEvaluator(
                run_dir=root / "maturity",
                backlog_path=root / "architecture_backlog.jsonl",
                pro_db_path=root / "pro_agents.db",
            )

            report = evaluator.write_reports()

            self.assertTrue((root / "maturity" / "maturity_gate_report.json").exists())
            self.assertTrue((root / "maturity" / "maturity_gate_report.md").exists())
            self.assertEqual(9, len(report["gates"]))
            self.assertIn(report["status"], {"passed", "partial"})
            loaded = json.loads(
                (root / "maturity" / "maturity_gate_report.json").read_text(encoding="utf-8")
            )

        self.assertIn("final_conclusion", loaded)


if __name__ == "__main__":
    unittest.main()
