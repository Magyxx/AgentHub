from __future__ import annotations

import json
import unittest
from pathlib import Path

from orchestrator.permissions import PermissionEngine, load_permission_policy
from orchestrator.project_profiles import load_project_profile
from orchestrator.proposals import (
    create_backlog_proposal,
    create_codex_evaluation,
    create_research_artifact,
    require_approved_for_task_plan,
)
from orchestrator.registries import (
    default_executor_registry,
    default_model_registry,
    default_tool_registry,
)


class V14OnboardingSmokeTest(unittest.TestCase):
    def test_jiyuju_project_profile_loads_for_current_miniprogram_repo(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")

        self.assertEqual("jiyuju", profile["project_id"])
        self.assertEqual("D:/code/road_to_boss", profile["repo_path"])
        self.assertEqual("projects/jiyuju/constraints.md", profile["constraints_file"])
        self.assertEqual("projects/jiyuju/permission_policy.json", profile["permission_policy_file"])
        self.assertEqual("miniprogram/", profile["main_dirs"]["miniprogram"])
        self.assertEqual("cloudfunctions/", profile["main_dirs"]["cloudfunctions"])
        self.assertEqual("database/", profile["main_dirs"]["database"])
        self.assertEqual("docs/", profile["main_dirs"]["docs"])
        self.assertIn(".env", profile["forbidden_files"])
        self.assertIn("**/*secret*", profile["forbidden_files"])

    def test_jiyuju_permission_policy_loads_and_blocks_secrets(self) -> None:
        policy = load_permission_policy("projects/jiyuju/permission_policy.json")
        engine = PermissionEngine(policy, workspace_root="D:/code/Muti-agent-Architecture")

        self.assertEqual("deny", engine.can_read(".env"))
        self.assertEqual("deny", engine.can_read("cloudfunctions/pay/real_secret.json"))
        self.assertEqual(
            "deny",
            engine.can_edit("miniprogram/pages/index/index.js", allowed_files=["runs/out.md"]),
        )
        self.assertEqual("ask", engine.can_call_mcp("db_write.update"))
        self.assertEqual("ask", engine.can_call_mcp("merge_to_main"))

    def test_default_registries_can_be_created(self) -> None:
        executors = default_executor_registry()
        models = default_model_registry()
        tools = default_tool_registry()

        self.assertIn("codex_exec", executors.names())
        self.assertIn("deepseek_flash", executors.names())
        self.assertEqual("deepseek", models.get("deepseek_pro").provider)
        self.assertTrue(tools.allowed_for_agent("github_repo_search", "architecture_self_upgrade_scout"))

    def test_long_lived_pro_output_cannot_directly_generate_executable_task_plan(self) -> None:
        artifact = create_research_artifact(
            agent_id="architecture_self_upgrade_scout",
            title="吉鱼局接入建议",
            content="建议进入影子模式接入检查。",
            source_summary="长期 Pro 研究建议，尚未经过用户审批。",
            evidence_level="inferred",
        )
        evaluation = create_codex_evaluation(
            source_artifact_id=artifact["artifact_id"],
            decision="candidate",
            rationale="可以进入 backlog，但不能直接执行。",
        )
        proposal = create_backlog_proposal(
            source_artifact_id=artifact["artifact_id"],
            codex_evaluation=evaluation,
            title="吉鱼局 V1.4 接入候选",
            summary="待用户审核后才允许生成可执行 task_plan。",
        )

        with self.assertRaises(PermissionError):
            require_approved_for_task_plan(proposal)

    def test_shadow_task_plan_draft_does_not_allow_business_code_writes(self) -> None:
        plan = json.loads(Path("runs/jiyuju-onboarding-001/task_plan.draft.json").read_text(encoding="utf-8"))

        self.assertEqual("jiyuju-onboarding-001", plan["request_id"])
        self.assertEqual("D:/code/Muti-agent-Architecture", plan["repo_path"])
        self.assertEqual(4, len(plan["tasks"]))
        for task in plan["tasks"]:
            self.assertEqual("D:/code/Muti-agent-Architecture", task["worktree"])
            self.assertEqual("shadow_readonly", task["inputs"]["mode"])
            for allowed_file in task["allowed_files"]:
                self.assertTrue(
                    allowed_file.startswith("runs/jiyuju-onboarding-001/"),
                    allowed_file,
                )
            forbidden_joined = "\n".join(task["forbidden_files"])
            self.assertIn("D:/code/road_to_boss/miniprogram/**", forbidden_joined)
            self.assertIn("D:/code/road_to_boss/cloudfunctions/**", forbidden_joined)


if __name__ == "__main__":
    unittest.main()
