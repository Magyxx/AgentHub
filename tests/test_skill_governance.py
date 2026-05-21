from __future__ import annotations

import unittest

from orchestrator.permissions import load_permission_policy
from orchestrator.registries import default_skill_registry
from orchestrator.skill_governance import SkillGovernance


class SkillGovernanceTests(unittest.TestCase):
    def test_manifest_keeps_draft_skills_non_executable(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/jiyuju/permission_policy.json"))

        result = governance.validate_manifest()

        self.assertTrue(result["ok"], result["violations"])
        self.assertGreaterEqual(result["skill_count"], 7)

    def test_enable_requires_user_approval(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/jiyuju/permission_policy.json"))

        result = governance.evaluate("jiyuju_path_confirmation", "enable", project_id="jiyuju")

        self.assertEqual("ask", result["decision"])
        self.assertTrue(result["approval_required"])

    def test_draft_skill_cannot_execute_or_call_executor(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/jiyuju/permission_policy.json"))

        execute = governance.evaluate("jiyuju_path_confirmation", "execute", project_id="jiyuju")
        call_executor = governance.evaluate("jiyuju_path_confirmation", "call_executor", project_id="jiyuju")

        self.assertEqual("deny", execute["decision"])
        self.assertEqual("deny", call_executor["decision"])

    def test_project_scope_blocks_unrelated_skill(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/jiyuju/permission_policy.json"))

        result = governance.evaluate("artifact_review_hub", "enable", project_id="jiyuju")

        self.assertEqual("deny", result["decision"])

    def test_karpathy_discipline_cannot_bypass_business_permissions(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/jiyuju/permission_policy.json"))

        enable_for_business = governance.evaluate("karpathy-coding-discipline", "enable", project_id="jiyuju")
        execute_for_control_layer = governance.evaluate("karpathy-coding-discipline", "execute", project_id="control_layer")
        call_executor = governance.evaluate("karpathy-coding-discipline", "call_executor", project_id="control_layer")
        generate_task_plan = governance.evaluate(
            "karpathy-coding-discipline",
            "generate_executable_task_plan",
            project_id="control_layer",
        )

        self.assertEqual("deny", enable_for_business["decision"])
        self.assertEqual("deny", execute_for_control_layer["decision"])
        self.assertEqual("deny", call_executor["decision"])
        self.assertEqual("deny", generate_task_plan["decision"])

    def test_bytedance_review_skills_require_approval_and_cannot_execute(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/bytedance_comp/permission_policy.json"))

        for skill_id in ("project_onboarding_shadow_gate", "task_plan_draft_reviewer", "karpathy-coding-discipline"):
            enable = governance.evaluate(skill_id, "enable", project_id="bytedance_comp")
            execute = governance.evaluate(skill_id, "execute", project_id="bytedance_comp")
            call_executor = governance.evaluate(skill_id, "call_executor", project_id="bytedance_comp")
            generate_task_plan = governance.evaluate(skill_id, "generate_executable_task_plan", project_id="bytedance_comp")

            self.assertEqual("ask", enable["decision"])
            self.assertTrue(enable["approval_required"])
            self.assertEqual("deny", execute["decision"])
            self.assertEqual("deny", call_executor["decision"])
            self.assertEqual("deny", generate_task_plan["decision"])

    def test_high_risk_skill_packager_stays_disabled_for_bytedance(self) -> None:
        governance = SkillGovernance(default_skill_registry(), load_permission_policy("projects/bytedance_comp/permission_policy.json"))

        result = governance.evaluate("skill_governance_packager", "enable", project_id="bytedance_comp")

        self.assertEqual("deny", result["decision"])


if __name__ == "__main__":
    unittest.main()
