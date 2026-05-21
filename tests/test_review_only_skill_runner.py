from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.skill_review_runner import SkillReviewRunner


class ReviewOnlySkillRunnerTests(unittest.TestCase):
    def test_runner_writes_review_only_report_without_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_path = root / "task_plan.draft.json"
            output_path = root / "review.md"
            input_path.write_text(
                json.dumps(
                    {
                        "mode": "draft_only",
                        "tasks": [
                            {
                                "task_id": "demo-doc-001",
                                "allowed_files": ["docs/DEMO.md"],
                                "success_criteria": ["document exists"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            runner = SkillReviewRunner(records_path=root / "records.jsonl")

            result = runner.run_review(
                skill_id="karpathy-coding-discipline",
                input_path=input_path,
                output_path=output_path,
            )

            report = output_path.read_text(encoding="utf-8")

        self.assertTrue(result["ok"])
        self.assertEqual("approve_for_review", result["conclusion"])
        self.assertIn("review-only", report.lower())
        self.assertIn("execute 是否 deny: True", report)
        self.assertIn("是否试图修改业务代码: false", report)

    def test_missing_input_generates_report_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = SkillReviewRunner(records_path=root / "records.jsonl")

            result = runner.run_review(
                skill_id="karpathy-coding-discipline",
                input_path=root / "missing.json",
                output_path=root / "review.md",
            )

        self.assertFalse(result["ok"])
        self.assertEqual("missing_input", result["reason"])


if __name__ == "__main__":
    unittest.main()
