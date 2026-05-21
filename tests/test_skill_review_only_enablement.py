from __future__ import annotations

import unittest

from orchestrator.skill_review_runner import SkillReviewRunner


class SkillReviewOnlyEnablementTests(unittest.TestCase):
    def test_level_1_review_only_state_is_non_executable(self) -> None:
        runner = SkillReviewRunner()

        validation = runner.validate()
        rows = {item["skill_id"]: item for item in runner.list()}

        self.assertTrue(validation["ok"], validation["errors"])
        self.assertFalse(runner.state["business_execution_enabled"])
        self.assertEqual(5, len(validation["level_1_review_only"]))
        self.assertEqual(2, len(validation["disabled"]))
        self.assertEqual("level_1_review_only", rows["karpathy-coding-discipline"]["level"])
        for row in rows.values():
            self.assertFalse(row["business_execution"])
            self.assertEqual("deny", row["execute"])
            self.assertEqual("deny", row["call_executor"])
            self.assertEqual("deny", row["approve"])


if __name__ == "__main__":
    unittest.main()
