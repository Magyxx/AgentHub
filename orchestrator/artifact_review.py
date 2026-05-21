from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from orchestrator.architecture_backlog import ArchitectureBacklogStore
from orchestrator.pro_agents import ProAgentService
from orchestrator.text_encoding import repair_text_fields


class ArtifactReviewService:
    """Read Pro artifacts and merge non-destructive review/backlog state."""

    def __init__(
        self,
        *,
        pro_db_path: str | Path = "runs/pro_agents/pro_agents.db",
        backlog_path: str | Path = "runs/pro_agents/architecture_backlog.jsonl",
    ) -> None:
        self.pro_db_path = Path(pro_db_path)
        self.pro_service = ProAgentService(
            db_path=self.pro_db_path,
            load_env=False,
            enable_deepseek=False,
        )
        self.backlog = ArchitectureBacklogStore(Path(backlog_path))

    def list_artifacts(
        self,
        *,
        agent_id: str | None = None,
        status: str | None = None,
        limit: int = 40,
    ) -> list[dict[str, Any]]:
        artifacts = self.pro_service.list_artifacts(agent_id=agent_id, limit=limit)
        items = [self._merge_review_state(item) for item in artifacts]
        if status:
            items = [
                item
                for item in items
                if item.get("backlog_status") == status or item.get("review_status") == status
            ]
        return [repair_text_fields(item) for item in items]

    def list_today_artifacts(self, *, agent_id: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
        artifacts = self.pro_service.list_today_artifacts(agent_id=agent_id, limit=limit)
        return [repair_text_fields(self._merge_review_state(item)) for item in artifacts]

    def get_artifact_detail(self, artifact_id: str) -> dict[str, Any] | None:
        artifact = self.pro_service.get_artifact(artifact_id)
        if artifact is None:
            return None
        item = self._merge_review_state(artifact)
        backlog = self.backlog.find_by_artifact(artifact_id)
        item.update(
            {
                "content": artifact.get("content", ""),
                "source_agent_id": artifact.get("agent_id", ""),
                "message_id": None,
                "tool_request_id": None,
                "codex_evaluation_id": backlog.get("codex_evaluation_id") if backlog else None,
                "proposal_id": backlog.get("proposal_id") if backlog else None,
                "in_backlog": backlog is not None,
                "backlog_record": backlog,
            }
        )
        return repair_text_fields(item)

    def create_backlog_from_artifact(
        self,
        artifact_id: str,
        *,
        project_id: str = "control_layer",
    ) -> dict[str, Any]:
        artifact = self.pro_service.get_artifact(artifact_id)
        if artifact is None:
            raise KeyError(f"artifact not found: {artifact_id}")
        return self.backlog.add_from_artifact(artifact, project_id=project_id)

    def list_pending_review(self, *, limit: int = 80) -> list[dict[str, Any]]:
        pending_statuses = {
            "not_started",
            "not_in_backlog",
            "pending_codex_evaluation",
            "codex_evaluated",
            "pending_user_review",
        }
        return [
            item
            for item in self.list_artifacts(limit=limit)
            if item.get("review_status") in pending_statuses
            or item.get("backlog_status") in pending_statuses
        ]

    def validate(self) -> dict[str, Any]:
        backlog_validation = self.backlog.validate()
        artifacts = self.list_artifacts(limit=200)
        return {
            "ok": backlog_validation["ok"],
            "artifact_count": len(artifacts),
            "pending_count": len(self.list_pending_review(limit=200)),
            "backlog": backlog_validation,
            "pro_db_path": str(self.pro_db_path),
        }

    def _merge_review_state(self, artifact: dict[str, Any]) -> dict[str, Any]:
        item = dict(artifact)
        backlog = self.backlog.find_by_artifact(str(artifact.get("artifact_id", "")))
        if backlog:
            item.update(
                {
                    "review_status": backlog.get("status"),
                    "backlog_status": backlog.get("status"),
                    "codex_decision": backlog.get("codex_decision"),
                    "user_decision": backlog.get("user_decision"),
                    "danger_level": backlog.get("danger_level"),
                    "backlog_id": backlog.get("backlog_id"),
                    "next_action": backlog.get("next_action"),
                }
            )
            return item
        if artifact.get("agent_id") == "ai_breakthrough_scout":
            item.update(
                {
                    "review_status": "learning_material",
                    "backlog_status": "deferred",
                    "codex_decision": "not_evaluated",
                    "user_decision": "deferred",
                    "danger_level": "low",
                    "backlog_id": None,
                    "next_action": "learning_review",
                }
            )
            return item
        item.update(
            {
                "review_status": "not_started",
                "backlog_status": "not_in_backlog",
                "codex_decision": "not_evaluated",
                "user_decision": "pending",
                "danger_level": "medium" if artifact.get("agent_id") == "architecture_self_upgrade_scout" else "low",
                "backlog_id": None,
                "next_action": "create_backlog",
            }
        )
        return item


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Review long-lived Pro artifacts without executing code.")
    parser.add_argument("--pro-db", default="runs/pro_agents/pro_agents.db")
    parser.add_argument("--backlog", default="runs/pro_agents/architecture_backlog.jsonl")
    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser("list")
    list_cmd.add_argument("--agent", default="")
    list_cmd.add_argument("--status", default="")
    list_cmd.add_argument("--limit", type=int, default=40)

    today = sub.add_parser("today")
    today.add_argument("--agent", default="")
    today.add_argument("--limit", type=int, default=80)

    show = sub.add_parser("show")
    show.add_argument("artifact_id")

    create = sub.add_parser("create-backlog")
    create.add_argument("artifact_id")
    create.add_argument("--project", default="control_layer")

    pending = sub.add_parser("pending")
    pending.add_argument("--limit", type=int, default=80)

    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    service = ArtifactReviewService(pro_db_path=args.pro_db, backlog_path=args.backlog)
    if args.command == "list":
        result = service.list_artifacts(
            agent_id=args.agent or None,
            status=args.status or None,
            limit=args.limit,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "today":
        result = service.list_today_artifacts(agent_id=args.agent or None, limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "show":
        result = service.get_artifact_detail(args.artifact_id)
        print(json.dumps(result or {"ok": False, "error": "artifact not found"}, ensure_ascii=False, indent=2))
        return
    if args.command == "create-backlog":
        result = service.create_backlog_from_artifact(args.artifact_id, project_id=args.project)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "pending":
        print(json.dumps(service.list_pending_review(limit=args.limit), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(service.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
