from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.executors.base import Executor
from orchestrator.graph import LocalProjectGraph, initial_state
from orchestrator.hooks import HookEngine
from orchestrator.permissions import PermissionEngine
from orchestrator.project_profiles import load_project_profile
from orchestrator.registries.executor_registry import ExecutorRegistry
from orchestrator.registries.model_registry import ModelProfile, ModelRegistry
from orchestrator.registries.skill_registry import SkillProfile, SkillRegistry
from orchestrator.registries.tool_registry import ToolProfile, ToolRegistry
from orchestrator.state import ExecutorResult, TaskSpec


class MockExecutor(Executor):
    name = "script"

    def run(self, task: TaskSpec) -> ExecutorResult:
        return {
            "task_id": task["task_id"],
            "status": "success",
            "summary": "mock only; no business execution",
            "changed_files": [],
            "commands_run": [],
            "tests": {"passed": True, "details": "mock"},
            "risks": [],
            "needs_human_review": False,
        }


class ModuleSwapReadinessTests(unittest.TestCase):
    def test_mock_executor_can_register_without_real_business_execution(self) -> None:
        registry = ExecutorRegistry()
        registry.register("script", MockExecutor)
        pool = registry.create_pool()

        result = pool.run(
            {
                "task_id": "mock-task",
                "title": "Mock",
                "role": "qa",
                "executor": "script",
                "worktree": ".",
                "allowed_files": [],
                "forbidden_files": [".env"],
                "inputs": {},
                "success_criteria": ["no business execution"],
            }
        )

        self.assertEqual("success", result["status"])
        self.assertEqual([], result["changed_files"])

    def test_mock_model_tool_skill_project_and_hook_are_swappable(self) -> None:
        model_registry = ModelRegistry()
        model_registry.register(
            ModelProfile(
                profile_id="mock_model",
                provider="mock",
                model_env="MOCK_MODEL",
                default_model="mock-1",
                intended_use="registry smoke test",
            )
        )

        tool_registry = ToolRegistry()
        tool_registry.register(
            ToolProfile(
                tool_name="db_write.mock_update",
                purpose="mock high-risk write",
                risk_level="high",
            )
        )
        permission = PermissionEngine()

        skill_registry = SkillRegistry()
        skill_registry.register(
            SkillProfile(
                skill_id="mock-review-skill",
                name="Mock Review Skill",
                purpose="review-only test",
                status="draft",
                load_policy="manual",
            )
        )

        with tempfile.TemporaryDirectory() as tmp:
            profile_path = Path(tmp) / "project_profile.json"
            profile_path.write_text(
                json.dumps({"project_id": "mock_project", "repo_path": "."}),
                encoding="utf-8",
            )
            profile = load_project_profile(profile_path)

        seen: list[str] = []
        hooks = HookEngine()
        hooks.register("PreToolRequest", lambda event: seen.append(str(event.payload["tool"])))
        hooks.emit("PreToolRequest", actor="test", payload={"tool": "db_write.mock_update"})

        self.assertEqual("mock", model_registry.get("mock_model").provider)
        self.assertEqual("high", tool_registry.get("db_write.mock_update").risk_level)
        self.assertEqual("ask", permission.can_call_mcp("db_write.mock_update"))
        self.assertEqual([], skill_registry.enabled_for_project("mock_project"))
        self.assertEqual("mock_project", profile["project_id"])
        self.assertEqual(["db_write.mock_update"], seen)

    def test_graph_can_receive_mock_executor_pool_without_changing_main_flow(self) -> None:
        registry = ExecutorRegistry()
        registry.register("script", MockExecutor)
        graph = LocalProjectGraph(executor_pool=registry.create_pool(), max_workers=1)
        state = initial_state("mock flow", ".")

        result = graph.run(state)

        self.assertIn("script-smoke-001", result["completed_tasks"])


if __name__ == "__main__":
    unittest.main()
