from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

SkillBacklogStatus = Literal[
    "new",
    "candidate_registered",
    "pending_codex_evaluation",
    "pending_user_review",
    "accepted",
    "rejected",
    "deferred",
    "converted_to_skill_draft",
    "archived",
]

DEFAULT_SKILL_BACKLOG_PATH = Path("projects/control_layer/skill_backlog.jsonl")


@dataclass(frozen=True)
class SkillBacklogRecord:
    backlog_id: str
    candidate_skill_id: str
    source_name: str
    title: str
    summary: str
    status: SkillBacklogStatus
    danger_level: Literal["low", "medium", "high"] = "medium"
    approval_required: bool = True
    install_status: str = "not_installed"
    enable_status: str = "not_enabled"
    project_id: str = "control_layer"
    registry_status: str = "draft_profile_created"
    user_decision: str = "pending"
    codex_decision: str = "not_evaluated"
    next_action: str = "codex_evaluate"
    created_at: str = ""
    rationale: str = ""
    principles: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SkillBacklogRecord":
        return cls(
            backlog_id=str(payload["backlog_id"]),
            candidate_skill_id=str(payload["candidate_skill_id"]),
            source_name=str(payload["source_name"]),
            title=str(payload["title"]),
            summary=str(payload["summary"]),
            status=payload.get("status", "new"),
            danger_level=payload.get("danger_level", "medium"),
            approval_required=bool(payload.get("approval_required", True)),
            install_status=str(payload.get("install_status", "not_installed")),
            enable_status=str(payload.get("enable_status", "not_enabled")),
            project_id=str(payload.get("project_id", "control_layer")),
            registry_status=str(payload.get("registry_status", "draft_profile_created")),
            user_decision=str(payload.get("user_decision", "pending")),
            codex_decision=str(payload.get("codex_decision", "not_evaluated")),
            next_action=str(payload.get("next_action", "codex_evaluate")),
            created_at=str(payload.get("created_at", "")),
            rationale=str(payload.get("rationale", "")),
            principles=tuple(str(item) for item in payload.get("principles", [])),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "backlog_id": self.backlog_id,
            "candidate_skill_id": self.candidate_skill_id,
            "source_name": self.source_name,
            "title": self.title,
            "summary": self.summary,
            "status": self.status,
            "danger_level": self.danger_level,
            "approval_required": self.approval_required,
            "install_status": self.install_status,
            "enable_status": self.enable_status,
            "project_id": self.project_id,
            "registry_status": self.registry_status,
            "user_decision": self.user_decision,
            "codex_decision": self.codex_decision,
            "next_action": self.next_action,
            "created_at": self.created_at,
            "rationale": self.rationale,
            "principles": list(self.principles),
        }


def load_skill_backlog(path: str | Path = DEFAULT_SKILL_BACKLOG_PATH) -> list[SkillBacklogRecord]:
    backlog_path = Path(path)
    if not backlog_path.exists():
        return []
    records: list[SkillBacklogRecord] = []
    for line in backlog_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(SkillBacklogRecord.from_dict(json.loads(line)))
    return records


def validate_skill_backlog(path: str | Path = DEFAULT_SKILL_BACKLOG_PATH) -> dict[str, Any]:
    records = load_skill_backlog(path)
    violations: list[dict[str, str]] = []
    for record in records:
        if record.install_status != "not_installed":
            violations.append({"backlog_id": record.backlog_id, "reason": "candidate must not be installed from backlog"})
        if record.enable_status != "not_enabled":
            violations.append({"backlog_id": record.backlog_id, "reason": "candidate must not be enabled from backlog"})
        if not record.approval_required:
            violations.append({"backlog_id": record.backlog_id, "reason": "candidate skill adoption must require approval"})
        if record.project_id != "control_layer":
            violations.append({"backlog_id": record.backlog_id, "reason": "candidate skill backlog must stay in control_layer"})
    return {
        "ok": not violations,
        "record_count": len(records),
        "violations": violations,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect control-layer skill backlog records.")
    parser.add_argument("--path", default=str(DEFAULT_SKILL_BACKLOG_PATH))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    if args.command == "list":
        print(json.dumps([record.to_dict() for record in load_skill_backlog(args.path)], ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(validate_skill_backlog(args.path), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
