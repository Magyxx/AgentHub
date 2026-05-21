from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from orchestrator.pro_agents import DEFAULT_RESEARCH_BRIEFS, ProAgentService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Long-lived DeepSeek Pro agent CLI")
    parser.add_argument("--repo-root", default=".", help="Repository root for .env.local loading")
    parser.add_argument("--db", default="runs/pro_agents/pro_agents.db", help="SQLite session DB path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List long-lived Pro agents")

    create = sub.add_parser("create", help="Create or replace a long-lived Pro agent role")
    create.add_argument("agent_id")
    create.add_argument("--name", required=True)
    create.add_argument("--title", default="长期 DeepSeek Pro")
    create.add_argument("--mission", required=True)
    create.add_argument("--seed-memory", default="")
    create.add_argument("--tool-hint", action="append", default=[])

    delete = sub.add_parser("delete", help="Delete one Pro agent role and all of its saved state")
    delete.add_argument("agent_id")

    clear = sub.add_parser("clear-memory", help="Clear one Pro agent's memory; clears chat history by default")
    clear.add_argument("agent_id")
    clear.add_argument(
        "--keep-history",
        action="store_true",
        help="Only clear summarized long-term memory, leaving transcript history intact",
    )

    chat = sub.add_parser("chat", help="Chat with one Pro agent")
    chat.add_argument("agent_id")
    chat.add_argument("--message", required=True)

    history = sub.add_parser("history", help="Show recent history for one Pro agent")
    history.add_argument("agent_id")
    history.add_argument("--limit", type=int, default=40)

    sub.add_parser("conversations", help="List Pro agent conversations with message counts")

    artifacts = sub.add_parser("artifacts", help="List saved Pro agent documents/artifacts")
    artifacts.add_argument("--agent", default="", help="Optional agent id")
    artifacts.add_argument("--limit", type=int, default=40)

    today = sub.add_parser("today", help="List today's saved Pro agent research documents/artifacts")
    today.add_argument("--agent", default="", help="Optional agent id")
    today.add_argument("--limit", type=int, default=80)

    artifact = sub.add_parser("artifact", help="Show one saved Pro agent document/artifact")
    artifact.add_argument("artifact_id")

    manual = sub.add_parser("manual", help="Ask DeepSeek Pro to write the tool manual")
    manual.add_argument("--output", default="docs/deepseek_pro_tool_manual.md")

    parallel = sub.add_parser("parallel", help="Send research briefs to multiple Pro agents in parallel")
    parallel.add_argument("--message", default="", help="Shared message for selected agents")
    parallel.add_argument("--agents", nargs="*", default=[], help="Agent ids; defaults to every Pro agent")
    parallel.add_argument(
        "--default-briefs",
        action="store_true",
        help="Use the built-in long-lived Pro agent research briefs",
    )
    parallel.add_argument("--max-workers", type=int, default=4)

    workflow = sub.add_parser("workflow", help="Run an automatic Pro-Agent-to-Codex workflow")
    workflow.add_argument(
        "workflow_id",
        choices=[
            "competitor-scout",
            "young-ux-scout",
            "persona-scout",
            "ai-tech-scout",
            "core-four",
            "self-upgrade-scout",
            "ai-breakthrough-scout",
        ],
        help="Workflow to run",
    )
    workflow.add_argument("--max-workers", type=int, default=8)

    tool = sub.add_parser("tool", help="Run a host-owned external tool")
    tool.add_argument("name")
    tool.add_argument("--args-json", default="{}")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    service = ProAgentService(repo_root=args.repo_root, db_path=args.db)

    if args.command == "list":
        print(json.dumps(service.list_agents(), ensure_ascii=False, indent=2))
        return
    if args.command == "create":
        result = service.create_agent(
            agent_id=args.agent_id,
            name=args.name,
            title=args.title,
            mission=args.mission,
            seed_memory=args.seed_memory,
            default_tool_hints=args.tool_hint,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "delete":
        result = service.delete_agent(args.agent_id)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "clear-memory":
        result = service.clear_memory(args.agent_id, include_messages=not args.keep_history)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "chat":
        result = service.chat(args.agent_id, args.message)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "history":
        if args.agent_id not in service.agents:
            print(json.dumps({"ok": False, "error": f"unknown pro agent: {args.agent_id}"}, ensure_ascii=False, indent=2))
            return
        print(json.dumps(service.store.list_messages(args.agent_id, args.limit), ensure_ascii=False, indent=2))
        return
    if args.command == "conversations":
        print(json.dumps(service.list_conversations(), ensure_ascii=False, indent=2))
        return
    if args.command == "artifacts":
        result = service.list_artifacts(agent_id=args.agent or None, limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "today":
        result = service.list_today_artifacts(agent_id=args.agent or None, limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "artifact":
        result = service.get_artifact(args.artifact_id)
        print(json.dumps(result or {"ok": False, "error": "artifact not found"}, ensure_ascii=False, indent=2))
        return
    if args.command == "manual":
        output = service.write_tool_manual(Path(args.output))
        print(str(output))
        return
    if args.command == "parallel":
        if args.default_briefs or not args.message.strip():
            requests = DEFAULT_RESEARCH_BRIEFS
        else:
            agent_ids = args.agents or list(service.agents)
            requests = {agent_id: args.message for agent_id in agent_ids}
        result = service.chat_many(requests, max_workers=args.max_workers)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "workflow":
        if args.workflow_id == "competitor-scout":
            result = service.run_competitor_scout_workflow(max_workers=args.max_workers)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "young-ux-scout":
            result = service.run_agent_tool_eval_workflow(
                "young_ux_scout",
                max_workers=args.max_workers,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "persona-scout":
            result = service.run_agent_tool_eval_workflow(
                "persona_scout",
                max_workers=args.max_workers,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "ai-tech-scout":
            result = service.run_agent_tool_eval_workflow(
                "ai_tech_scout",
                max_workers=args.max_workers,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "core-four":
            result = service.run_core_four_tool_eval_workflow(max_workers=args.max_workers)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "self-upgrade-scout":
            result = service.run_self_upgrade_scout_workflow(max_workers=args.max_workers)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if args.workflow_id == "ai-breakthrough-scout":
            result = service.run_ai_breakthrough_scout_workflow(max_workers=args.max_workers)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
    if args.command == "tool":
        result = service.tools.run(args.name, json.loads(args.args_json))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
