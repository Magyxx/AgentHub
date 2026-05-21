from __future__ import annotations

import unittest

from orchestrator.tool_source_registry import ToolSourceRegistry


class ToolSourceRegistryTests(unittest.TestCase):
    def test_default_sources_validate(self) -> None:
        registry = ToolSourceRegistry()
        validation = registry.validate()

        self.assertTrue(validation["ok"])
        self.assertGreaterEqual(validation["source_count"], 11)

    def test_real_tool_sources_default_to_ask(self) -> None:
        registry = ToolSourceRegistry()

        github = registry.get("github_public_search")
        dry = registry.get("dry_run_source")
        manual = registry.get("manual_source")

        self.assertTrue(github.requires_permission)
        self.assertTrue(github.requires_network)
        self.assertEqual("ask", github.permission_action)
        self.assertEqual("allow", dry.permission_action)
        self.assertFalse(manual.requires_network)

    def test_deprecated_github_search_has_replacements(self) -> None:
        registry = ToolSourceRegistry()

        deprecated = registry.get("github_search")

        self.assertTrue(deprecated.deprecated)
        self.assertEqual("disabled", deprecated.default_mode)
        self.assertEqual("deny", deprecated.permission_action)
        self.assertIn("github_repo_read", deprecated.replacement)
        self.assertIn("github_public_search", deprecated.replacement)


if __name__ == "__main__":
    unittest.main()
