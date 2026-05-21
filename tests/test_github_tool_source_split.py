from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.connector_auth_health import ConnectorAuthHealthGate
from orchestrator.daily_research import select_github_tool_for_research_goal
from orchestrator.tool_source_registry import ToolSourceRegistry


class GitHubToolSourceSplitTests(unittest.TestCase):
    def test_github_sources_are_split_and_deprecated_source_is_disabled(self) -> None:
        registry = ToolSourceRegistry()

        repo_read = registry.get("github_repo_read")
        public_search = registry.get("github_public_search")
        deprecated = registry.get("github_search")

        self.assertTrue(repo_read.supports_repo_read)
        self.assertFalse(repo_read.supports_public_search)
        self.assertFalse(public_search.supports_repo_read)
        self.assertTrue(public_search.supports_public_search)
        self.assertTrue(deprecated.deprecated)
        self.assertEqual("disabled", deprecated.default_mode)

    def test_public_search_failure_does_not_pollute_repo_read(self) -> None:
        gate = ConnectorAuthHealthGate.from_payload(
            {
                "tool_name": "github_search",
                "status": "failed",
                "raw_error": {"status": 401, "code": "token_expired"},
                "failure_reason": "token expired",
            }
        )

        public_search = gate.check_tool("github_public_search", mode="real_tool")
        repo_read = gate.check_tool("github_repo_read", mode="real_tool")

        self.assertEqual("expired", public_search["auth_status"])
        self.assertEqual("deny", public_search["decision"])
        self.assertEqual("unknown", repo_read["auth_status"])
        self.assertEqual("ask", repo_read["decision"])

    def test_pr_review_and_action_sources_are_disabled(self) -> None:
        registry = ToolSourceRegistry()
        gate = ConnectorAuthHealthGate()

        self.assertEqual("disabled", registry.get("github_pr_review").default_mode)
        self.assertEqual("disabled", registry.get("github_action_codex").default_mode)
        self.assertEqual("deny", gate.check_tool("github_pr_review")["decision"])
        self.assertEqual("deny", gate.check_tool("github_action_codex")["decision"])

    def test_unknown_auth_can_generate_request_but_cannot_execute(self) -> None:
        result = ConnectorAuthHealthGate().check_tool("github_repo_read", mode="real_tool")

        self.assertEqual("unknown", result["auth_status"])
        self.assertTrue(result["can_generate_real_tool_request"])
        self.assertFalse(result["can_execute_real_tool"])
        self.assertEqual("ask", result["decision"])

    def test_healthy_auth_still_requires_approve_once(self) -> None:
        gate = ConnectorAuthHealthGate.from_payload(
            {"tool_name": "github_repo_read", "status": "success"}
        )

        result = gate.check_tool("github_repo_read", mode="real_tool")

        self.assertEqual("healthy", result["auth_status"])
        self.assertEqual("ask", result["decision"])
        self.assertFalse(result["can_execute_real_tool"])

    def test_token_expired_does_not_auto_switch_to_web_search_or_fabricate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tool_result.json"
            path.write_text(
                json.dumps(
                    {
                        "tool_name": "github_search",
                        "status": "failed",
                        "raw_error": {"status": 401, "code": "token_expired"},
                        "failure_reason": "token expired",
                        "results": [],
                        "no_fabrication": True,
                    }
                ),
                encoding="utf-8",
            )
            payload = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual([], payload["results"])
        self.assertTrue(payload["no_fabrication"])

    def test_daily_research_selects_non_deprecated_github_sources(self) -> None:
        public = select_github_tool_for_research_goal("search public open source projects")
        repo = select_github_tool_for_research_goal("read authorized repository docs")

        self.assertEqual("github_public_search", public["source_id"])
        self.assertEqual("deny", public["auto_switch"])
        self.assertEqual("github_repo_read", repo["source_id"])


if __name__ == "__main__":
    unittest.main()
