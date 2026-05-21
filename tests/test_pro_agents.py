from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.pro_agents import DEFAULT_RESEARCH_BRIEFS, ProAgentService


class FakeToolRegistry:
    def describe(self) -> list[dict[str, object]]:
        return [
            {"name": "github_repo_search"},
            {"name": "github_repo_fetch"},
            {"name": "github_readme_fetch"},
            {"name": "url_fetch"},
            {"name": "hackernews_search"},
            {"name": "arxiv_search"},
        ]

    def run(self, name: str, arguments: dict[str, object]) -> dict[str, object]:
        if name == "github_repo_search":
            return {
                "ok": True,
                "tool": name,
                "query": arguments.get("query"),
                "results": [
                    {
                        "name": "agnaistic/agnai",
                        "url": "https://github.com/agnaistic/agnai",
                        "stars": 1234,
                        "language": "TypeScript",
                        "description": "AI roleplay and character chat",
                        "updated_at": "2026-05-01T00:00:00Z",
                    }
                ],
            }
        if name == "github_repo_fetch":
            return {
                "ok": True,
                "tool": name,
                "repo": arguments.get("repo"),
                "result": {
                    "name": "agnaistic/agnai",
                    "url": "https://github.com/agnaistic/agnai",
                    "stars": 1234,
                    "language": "TypeScript",
                    "description": "AI roleplay and character chat",
                    "updated_at": "2026-05-01T00:00:00Z",
                },
            }
        if name == "github_readme_fetch":
            return {
                "ok": True,
                "tool": name,
                "repo": arguments.get("repo"),
                "excerpt": "Character cards, chat UI, persona memory.",
            }
        if name == "url_fetch":
            return {
                "ok": True,
                "tool": name,
                "url": arguments.get("url"),
                "excerpt": "Official product page.",
            }
        if name == "hackernews_search":
            return {
                "ok": True,
                "tool": name,
                "query": arguments.get("query"),
                "results": [
                    {
                        "title": "Show HN: A small multi-agent workflow",
                        "url": "https://news.ycombinator.com/item?id=1",
                        "points": 88,
                        "comments": 12,
                        "created_at": "2026-05-01T00:00:00Z",
                    }
                ],
            }
        if name == "arxiv_search":
            return {
                "ok": True,
                "tool": name,
                "query": arguments.get("query"),
                "results": [
                    {
                        "title": "A New Multimodal Agent Benchmark",
                        "url": "https://arxiv.org/abs/2605.00001",
                        "published": "2026-05-15T00:00:00Z",
                        "updated": "2026-05-15T00:00:00Z",
                        "authors": ["Ada Researcher"],
                        "categories": ["cs.AI", "cs.CL"],
                        "abstract": "A benchmark for multimodal agents.",
                    }
                ],
            }
        return {"ok": False, "error": "unknown fake tool"}


class ProAgentTests(unittest.TestCase):
    def test_list_agents_contains_seeded_long_lived_agents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            agents = service.list_agents()

        self.assertEqual(6, len(agents))
        self.assertEqual("similar_project_scout", agents[0]["agent_id"])
        self.assertIn("github_repo_search", agents[0]["tool_hints"])
        self.assertIn("architecture_self_upgrade_scout", {agent["agent_id"] for agent in agents})
        self.assertIn("ai_breakthrough_scout", {agent["agent_id"] for agent in agents})

    def test_chat_persists_history_without_deepseek_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            result = service.chat("ai_tech_scout", "你是谁？")
            history = service.store.list_messages("ai_tech_scout")

        self.assertTrue(result["ok"])
        self.assertEqual(2, len(history))
        self.assertEqual("user", history[0]["role"])
        self.assertEqual("assistant", history[1]["role"])

    def test_chat_many_runs_default_briefs_without_deepseek_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            result = service.chat_many(DEFAULT_RESEARCH_BRIEFS, max_workers=4)

        self.assertTrue(result["ok"])
        self.assertEqual(set(DEFAULT_RESEARCH_BRIEFS), set(result["results"]))

    def test_dispatch_chat_returns_visible_call_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            result = service.dispatch_chat(
                agent_ids=["ai_tech_scout", "architecture_self_upgrade_scout"],
                message="请一起评估当前架构。",
                max_workers=2,
            )

        self.assertTrue(result["ok"])
        self.assertEqual(2, len(result["calls"]))
        self.assertEqual("deepseek_call", result["events"][1]["kind"])
        self.assertEqual(
            ["ai_tech_scout", "architecture_self_upgrade_scout"],
            result["events"][1]["agent_ids"],
        )
        self.assertEqual("agent_reply", result["events"][2]["kind"])

    def test_create_custom_agent_persists_across_service_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "agents.db"
            service = ProAgentService(
                repo_root=tmp,
                db_path=db_path,
                load_env=False,
                enable_deepseek=False,
            )
            created = service.create_agent(
                agent_id="architecture_researcher",
                name="架构研究 Pro",
                title="长期架构研究员",
                mission="长期研究多智能体架构演进。",
                seed_memory="偏好：先从架构边界判断。",
                default_tool_hints=["codex_evaluation_handoff"],
            )
            service.chat("architecture_researcher", "记住：长期角色和短期 executor 分离。")

            restarted = ProAgentService(
                repo_root=tmp,
                db_path=db_path,
                load_env=False,
                enable_deepseek=False,
            )
            agent_ids = {agent["agent_id"] for agent in restarted.list_agents()}
            history = restarted.store.list_messages("architecture_researcher")

        self.assertTrue(created["ok"])
        self.assertIn("architecture_researcher", agent_ids)
        self.assertEqual(2, len(history))

    def test_clear_memory_resets_role_without_deleting_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            service.chat("ai_tech_scout", "请记住：这个任务会持续很多天。")
            cleared = service.clear_memory("ai_tech_scout")
            agent_ids = {agent["agent_id"] for agent in service.list_agents()}
            history = service.store.list_messages("ai_tech_scout")

        self.assertTrue(cleared["ok"])
        self.assertIn("ai_tech_scout", agent_ids)
        self.assertEqual([], history)
        self.assertIn("重点方向", cleared["memory"])

    def test_delete_agent_removes_saved_state_and_does_not_reseed_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "agents.db"
            service = ProAgentService(
                repo_root=tmp,
                db_path=db_path,
                load_env=False,
                enable_deepseek=False,
            )
            service.chat("ai_tech_scout", "这条历史应该随角色删除。")
            deleted = service.delete_agent("ai_tech_scout")

            restarted = ProAgentService(
                repo_root=tmp,
                db_path=db_path,
                load_env=False,
                enable_deepseek=False,
            )
            agent_ids = {agent["agent_id"] for agent in restarted.list_agents()}
            history = restarted.store.list_messages("ai_tech_scout")

        self.assertTrue(deleted["ok"])
        self.assertNotIn("ai_tech_scout", agent_ids)
        self.assertEqual([], history)

    def test_tool_registry_describes_external_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            tool_names = {tool["name"] for tool in service.tools.describe()}

        self.assertIn("github_repo_search", tool_names)
        self.assertIn("github_repo_fetch", tool_names)
        self.assertIn("github_readme_fetch", tool_names)
        self.assertIn("url_fetch", tool_names)
        self.assertIn("hackernews_search", tool_names)
        self.assertIn("arxiv_search", tool_names)
        self.assertIn("codex_evaluation_handoff", tool_names)

    def test_artifacts_and_conversation_summaries_are_visible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                load_env=False,
                enable_deepseek=False,
            )
            service.chat("ai_tech_scout", "# 调研文档\n\n" + "长期记忆与 artifact 可见性。\n" * 80)
            artifacts = service.list_artifacts(agent_id="ai_tech_scout")
            artifact = service.get_artifact(artifacts[0]["artifact_id"])
            conversations = service.list_conversations()

        self.assertEqual(1, len(artifacts))
        self.assertIn("调研文档", artifact["content"])  # type: ignore[index]
        self.assertIn("ai_tech_scout", {item["agent_id"] for item in conversations})

    def test_competitor_workflow_returns_report_and_codex_evaluation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                tools=FakeToolRegistry(),  # type: ignore[arg-type]
                load_env=False,
                enable_deepseek=False,
            )
            result = service.run_competitor_scout_workflow(max_workers=4)
            history = service.store.list_messages("similar_project_scout")

        self.assertTrue(result["ok"])
        self.assertIn("竞品侦察报告", result["report"])
        self.assertTrue(result["codex_evaluation"]["approval_required"])
        self.assertGreaterEqual(len(history), 2)

    def test_self_upgrade_workflow_returns_report_and_saved_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                tools=FakeToolRegistry(),  # type: ignore[arg-type]
                load_env=False,
                enable_deepseek=False,
            )
            result = service.run_self_upgrade_scout_workflow(max_workers=4)
            artifact = service.get_artifact(result["artifact_id"])

        self.assertTrue(result["ok"])
        self.assertIn("架构自我升级", result["report"])
        self.assertTrue(result["codex_evaluation"]["approval_required"])
        self.assertIsNotNone(artifact)

    def test_ai_breakthrough_workflow_returns_learning_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                tools=FakeToolRegistry(),  # type: ignore[arg-type]
                load_env=False,
                enable_deepseek=False,
            )
            result = service.run_ai_breakthrough_scout_workflow(max_workers=4)
            today = service.list_today_artifacts(agent_id="ai_breakthrough_scout")

        self.assertTrue(result["ok"])
        self.assertIn("AI 技术突破", result["report"])
        self.assertTrue(result["codex_evaluation"]["approval_required"])
        self.assertTrue(any(item["artifact_id"] == result["artifact_id"] for item in today))

    def test_agent_tool_eval_workflow_returns_codex_approval_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                tools=FakeToolRegistry(),  # type: ignore[arg-type]
                load_env=False,
                enable_deepseek=False,
            )
            result = service.run_agent_tool_eval_workflow("young_ux_scout", max_workers=4)
            artifact = service.get_artifact(result["artifact_id"])

        self.assertTrue(result["ok"])
        self.assertEqual("young_ux_scout", result["agent_id"])
        self.assertIn("工具回填研究报告", result["report"])
        self.assertTrue(result["codex_evaluation"]["approval_required"])
        self.assertIsNotNone(artifact)

    def test_core_four_tool_eval_workflow_returns_summary_for_user_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = ProAgentService(
                repo_root=tmp,
                db_path=Path(tmp) / "agents.db",
                tools=FakeToolRegistry(),  # type: ignore[arg-type]
                load_env=False,
                enable_deepseek=False,
            )
            result = service.run_core_four_tool_eval_workflow(max_workers=4)
            artifact = service.get_artifact(result["artifact_id"])

        self.assertTrue(result["ok"])
        self.assertEqual("core_four_tool_eval", result["workflow"])
        self.assertIn("similar_project_scout", result["results"])
        self.assertIn("young_ux_scout", result["results"])
        self.assertIn("persona_scout", result["results"])
        self.assertIn("ai_tech_scout", result["results"])
        self.assertTrue(result["codex_evaluation"]["approval_required"])
        self.assertIn("四角色总评估", result["codex_evaluation"]["markdown"])
        self.assertIsNotNone(artifact)


if __name__ == "__main__":
    unittest.main()
