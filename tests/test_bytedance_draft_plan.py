from __future__ import annotations

import json
import unittest
from pathlib import Path


class BytedanceDraftPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.plan = json.loads(Path("runs/bytedance-comp-draft-001/task_plan.draft.json").read_text(encoding="utf-8"))
        self.skill_plan = json.loads(Path("runs/bytedance-comp-draft-001/skill_review_only_plan.json").read_text(encoding="utf-8"))

    def test_task_plan_stays_draft_only(self) -> None:
        self.assertEqual("draft_only", self.plan["mode"])
        self.assertTrue(self.plan["execution_locked"])
        self.assertTrue(self.plan["requires_user_approval_before_execution"])
        self.assertEqual("bytedance_comp", self.plan["project_id"])

    def test_skill_review_only_does_not_enable_execution(self) -> None:
        self.assertFalse(self.skill_plan["business_repo_modified"])
        self.assertFalse(self.skill_plan["external_skill_installed"])
        self.assertFalse(self.skill_plan["skill_enabled"])
        for candidate in self.skill_plan["review_candidates"]:
            self.assertEqual("ask", candidate["enable_decision"])
            self.assertEqual("deny", candidate["execute_decision"])
            self.assertEqual("deny", candidate["call_executor_decision"])
            self.assertEqual("deny", candidate["approval_decision"])

    def test_allowed_files_are_precise(self) -> None:
        forbidden_allowed_files = {
            "app.js",
            "server.py",
            "multi_agent/**",
            "tools/**",
            "data/**",
            "data/pro_agents.db",
        }
        for task in self.plan["tasks"]:
            allowed_files = set(task["allowed_files"])
            self.assertFalse(allowed_files & forbidden_allowed_files, task["task_id"])
            for path in allowed_files:
                self.assertNotIn("**", path, task["task_id"])

    def test_next_step_is_user_review_not_execution(self) -> None:
        self.assertEqual("user_review_draft_plan_only", self.plan["next_allowed_action"])
        self.assertIn("启用 Skill 到业务执行", "".join(self.plan["explicitly_not_allowed"]))


if __name__ == "__main__":
    unittest.main()
