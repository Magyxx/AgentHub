from __future__ import annotations

import json
import unittest
from pathlib import Path


class SkillEnablementPlanTests(unittest.TestCase):
    def test_bytedance_skill_enablement_plan_is_review_only(self) -> None:
        plan = json.loads(Path("runs/bytedance-comp-onboarding-001/skill_enablement_plan.json").read_text(encoding="utf-8"))

        self.assertEqual("review_plan_only", plan["mode"])
        self.assertTrue(plan["no_external_skill_install"])
        self.assertTrue(plan["no_skill_enabled"])
        self.assertTrue(plan["no_business_execution"])
        self.assertEqual("deny", plan["governance_baseline"]["execute"])
        self.assertEqual("deny", plan["governance_baseline"]["call_executor"])
        self.assertEqual("deny", plan["governance_baseline"]["generate_executable_task_plan"])
        self.assertEqual("deny", plan["governance_baseline"]["approve"])

    def test_karpathy_is_only_a_review_candidate(self) -> None:
        plan = json.loads(Path("runs/bytedance-comp-onboarding-001/skill_enablement_plan.json").read_text(encoding="utf-8"))
        candidates = {item["skill_id"]: item for item in plan["review_stage_candidates"]}

        self.assertIn("karpathy-coding-discipline", candidates)
        self.assertEqual("review_only", candidates["karpathy-coding-discipline"]["stage"])
        self.assertEqual("ask", candidates["karpathy-coding-discipline"]["enable_decision_without_user_approval"])
        self.assertEqual("deny", candidates["karpathy-coding-discipline"]["execution_decision"])


if __name__ == "__main__":
    unittest.main()
