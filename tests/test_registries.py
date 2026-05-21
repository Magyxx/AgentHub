from __future__ import annotations

import unittest

from orchestrator.registries import (
    default_executor_registry,
    default_model_registry,
    default_skill_registry,
    default_tool_registry,
)


class RegistryTests(unittest.TestCase):
    def test_default_executor_registry_creates_pool(self) -> None:
        registry = default_executor_registry()
        pool = registry.create_pool()

        self.assertIn("codex_exec", registry.names())
        self.assertIn("deepseek_pro_3", registry.names())
        self.assertIn("script", pool.executors)

    def test_default_model_registry_separates_profiles_from_executors(self) -> None:
        registry = default_model_registry()

        self.assertEqual("deepseek", registry.get("deepseek_pro").provider)
        self.assertEqual("DEEPSEEK_FLASH_MODEL", registry.get("deepseek_flash").model_env)

    def test_default_tool_registry_limits_context_by_agent(self) -> None:
        registry = default_tool_registry()

        self.assertTrue(registry.allowed_for_agent("arxiv_search", "ai_breakthrough_scout"))
        self.assertFalse(registry.allowed_for_agent("arxiv_search", "similar_project_scout"))
        self.assertEqual("on_demand", registry.get("github_repo_search").load_policy)

    def test_default_skill_registry_keeps_skills_as_drafts(self) -> None:
        registry = default_skill_registry()

        self.assertIn("karpathy-coding-discipline", registry.names())
        self.assertIn("jiyuju_path_confirmation", registry.names())
        self.assertIn("skill_governance_packager", registry.names())
        self.assertEqual([], registry.enabled_for_project("jiyuju"))
        self.assertEqual("draft", registry.get("artifact_review_hub").status)
        self.assertEqual("draft", registry.get("karpathy-coding-discipline").status)


if __name__ == "__main__":
    unittest.main()
