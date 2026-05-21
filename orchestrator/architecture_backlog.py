from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from orchestrator.audit import utc_now
from orchestrator.pro_agents import ProAgentService
from orchestrator.text_encoding import repair_text_fields, repair_utf8_mojibake

BacklogStatus = Literal[
    "new",
    "pending_codex_evaluation",
    "codex_evaluated",
    "pending_user_review",
    "accepted",
    "rejected",
    "deferred",
    "converted_to_proposal",
    "converted_to_task_plan",
    "archived",
]
DangerLevel = Literal["low", "medium", "high"]

BACKLOG_STATUSES: set[str] = {
    "new",
    "pending_codex_evaluation",
    "codex_evaluated",
    "pending_user_review",
    "accepted",
    "rejected",
    "deferred",
    "converted_to_proposal",
    "converted_to_task_plan",
    "archived",
}

HIGH_RISK_KEYWORDS = (
    "permission",
    "approval",
    "tool",
    "executor",
    "merge",
    "db write",
    "database write",
    "权限",
    "审批",
    "工具",
    "执行器",
    "合并",
    "写库",
    "数据库",
    "迁移",
)

EXTRA_HIGH_RISK_KEYWORDS = (
    "权限",
    "审批",
    "工具调用",
    "执行器",
    "合并",
    "写库",
    "数据库",
    "迁移",
    "db_write",
    "tool call",
)


@dataclass(frozen=True)
class ArchitectureBacklogStore:
    path: Path = Path("runs/pro_agents/architecture_backlog.jsonl")

    def list(self) -> list[dict[str, Any]]:
        latest: dict[str, dict[str, Any]] = {}
        if not self.path.exists():
            return []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = repair_text_fields(json.loads(line))
            backlog_id = str(item.get("backlog_id", ""))
            if backlog_id:
                latest[backlog_id] = item
        return sorted(latest.values(), key=lambda item: str(item.get("created_at", "")))

    def get(self, backlog_id: str) -> dict[str, Any] | None:
        for item in self.list():
            if item.get("backlog_id") == backlog_id:
                return item
        return None

    def find_by_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        for item in self.list():
            if item.get("source_artifact_id") == artifact_id:
                return item
        return None

    def add_from_artifact(
        self,
        artifact: dict[str, Any],
        *,
        project_id: str = "control_layer",
        status: BacklogStatus | None = None,
        danger_level: DangerLevel | None = None,
    ) -> dict[str, Any]:
        artifact_id = str(artifact.get("artifact_id", ""))
        if not artifact_id:
            raise ValueError("artifact_id is required")
        existing = self.find_by_artifact(artifact_id)
        if existing:
            return existing

        agent_id = str(artifact.get("agent_id", ""))
        title = repair_utf8_mojibake(str(artifact.get("title") or artifact_id))
        content = repair_utf8_mojibake(str(artifact.get("content") or artifact.get("excerpt") or ""))
        summary = _summarize(content)
        inferred_danger = danger_level or infer_danger_level(title=title, summary=summary, agent_id=agent_id)
        inferred_status = status or infer_initial_status(agent_id=agent_id)
        now = utc_now()
        record = {
            "backlog_id": self._next_id(),
            "source_artifact_id": artifact_id,
            "source_agent_id": agent_id,
            "project_id": project_id,
            "title": title,
            "summary": summary,
            "status": inferred_status,
            "danger_level": inferred_danger,
            "approval_required": inferred_danger == "high" or inferred_status not in {"deferred", "archived"},
            "approval_reason": approval_reason(inferred_danger, title),
            "codex_decision": "not_evaluated",
            "user_decision": "deferred" if inferred_status == "deferred" else "pending",
            "next_action": "learning_review" if inferred_status == "deferred" else "codex_evaluate",
            "created_at": now,
            "updated_at": now,
            "status_history": [inferred_status],
        }
        self.append(record)
        return record

    def set_status(self, backlog_id: str, status: BacklogStatus) -> dict[str, Any]:
        if status not in BACKLOG_STATUSES:
            raise ValueError(f"unsupported backlog status: {status}")
        current = self.get(backlog_id)
        if current is None:
            raise KeyError(f"backlog not found: {backlog_id}")
        self._validate_transition(current, status)
        updated = dict(current)
        history = list(updated.get("status_history", []))
        if status not in history:
            history.append(status)
        updated["status"] = status
        updated["status_history"] = history
        updated["updated_at"] = utc_now()
        if status == "codex_evaluated":
            updated["codex_decision"] = "accepted"
            updated["next_action"] = "user_review"
        elif status == "pending_user_review":
            updated["next_action"] = "user_review"
        elif status == "accepted":
            updated["user_decision"] = "approved"
            updated["next_action"] = "convert_to_proposal"
        elif status in {"rejected", "deferred", "archived"}:
            updated["user_decision"] = status
            updated["next_action"] = "none"
        elif status == "converted_to_proposal":
            updated["next_action"] = "draft_task_plan_after_approval"
        elif status == "converted_to_task_plan":
            updated["next_action"] = "task_plan_created"
        self.append(updated)
        return updated

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        warnings: list[str] = []
        for item in self.list():
            backlog_id = str(item.get("backlog_id", ""))
            status = str(item.get("status", ""))
            if status not in BACKLOG_STATUSES:
                errors.append(f"{backlog_id}: unsupported status {status}")
            if item.get("danger_level") == "high" and not item.get("approval_required"):
                errors.append(f"{backlog_id}: high danger must require approval")
            if status == "converted_to_task_plan":
                history = set(item.get("status_history", []))
                if "codex_evaluated" not in history or "accepted" not in history:
                    errors.append(
                        f"{backlog_id}: converted_to_task_plan requires codex_evaluated and accepted history"
                    )
            if status == "converted_to_task_plan" and item.get("user_decision") not in {
                "approved",
                "accepted",
            }:
                errors.append(f"{backlog_id}: task plan conversion requires user approval")
            if not item.get("source_artifact_id"):
                warnings.append(f"{backlog_id}: missing source_artifact_id")
        return {
            "ok": not errors,
            "path": str(self.path),
            "record_count": len(self.list()),
            "errors": errors,
            "warnings": warnings,
        }

    def append(self, record: dict[str, Any]) -> None:
        if record.get("danger_level") == "high" and not record.get("approval_required"):
            raise ValueError("high danger backlog must require approval")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _validate_transition(self, current: dict[str, Any], status: str) -> None:
        if status == "converted_to_task_plan":
            history = set(current.get("status_history", []))
            if "codex_evaluated" not in history or "accepted" not in history:
                raise PermissionError(
                    "converted_to_task_plan requires codex_evaluated and accepted history"
                )

    def _next_id(self) -> str:
        prefix = datetime.now(UTC).strftime("arch-backlog-%Y%m%d")
        existing = [
            item
            for item in self.list()
            if str(item.get("backlog_id", "")).startswith(prefix)
        ]
        return f"{prefix}-{len(existing) + 1:03d}"


def infer_initial_status(*, agent_id: str) -> BacklogStatus:
    if agent_id == "ai_breakthrough_scout":
        return "deferred"
    return "pending_codex_evaluation"


def infer_danger_level(*, title: str, summary: str, agent_id: str) -> DangerLevel:
    if agent_id == "ai_breakthrough_scout":
        return "low"
    text = f"{title}\n{summary}".lower()
    if any(keyword in text for keyword in HIGH_RISK_KEYWORDS + EXTRA_HIGH_RISK_KEYWORDS):
        return "high"
    if agent_id == "architecture_self_upgrade_scout":
        return "medium"
    return "low"


def approval_reason(danger_level: DangerLevel, title: str) -> str:
    if danger_level == "high":
        return "该建议涉及权限、审批、工具调用、执行器、merge 或 DB write 等高风险控制层边界"
    if danger_level == "medium":
        return "该建议可能影响控制层工作台、研究产物审核链路或长期 Pro 治理"
    return f"低风险研究记录：{title}"


def add_from_artifact_id(
    artifact_id: str,
    *,
    project_id: str = "control_layer",
    backlog_path: str | Path = "runs/pro_agents/architecture_backlog.jsonl",
    pro_db_path: str | Path = "runs/pro_agents/pro_agents.db",
) -> dict[str, Any]:
    service = ProAgentService(db_path=pro_db_path, load_env=False, enable_deepseek=False)
    artifact = service.get_artifact(artifact_id)
    if artifact is None:
        raise KeyError(f"artifact not found: {artifact_id}")
    return ArchitectureBacklogStore(Path(backlog_path)).add_from_artifact(
        artifact,
        project_id=project_id,
    )


def _summarize(content: str, limit: int = 300) -> str:
    compact = " ".join(content.strip().split())
    return compact[:limit]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage architecture backlog JSONL records.")
    parser.add_argument("--path", default="runs/pro_agents/architecture_backlog.jsonl")
    parser.add_argument("--pro-db", default="runs/pro_agents/pro_agents.db")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list")

    show = sub.add_parser("show")
    show.add_argument("backlog_id")

    add = sub.add_parser("add-from-artifact")
    add.add_argument("--artifact-id", required=True)
    add.add_argument("--project", default="control_layer")

    status = sub.add_parser("set-status")
    status.add_argument("--backlog-id", required=True)
    status.add_argument("--status", required=True, choices=sorted(BACKLOG_STATUSES))

    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    store = ArchitectureBacklogStore(Path(args.path))
    if args.command == "list":
        print(json.dumps(store.list(), ensure_ascii=False, indent=2))
        return
    if args.command == "show":
        item = store.get(args.backlog_id)
        print(json.dumps(item or {"ok": False, "error": "backlog not found"}, ensure_ascii=False, indent=2))
        return
    if args.command == "add-from-artifact":
        item = add_from_artifact_id(
            args.artifact_id,
            project_id=args.project,
            backlog_path=args.path,
            pro_db_path=args.pro_db,
        )
        print(json.dumps(item, ensure_ascii=False, indent=2))
        return
    if args.command == "set-status":
        item = store.set_status(args.backlog_id, args.status)
        print(json.dumps(item, ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(store.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
