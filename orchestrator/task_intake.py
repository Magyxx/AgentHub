from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger
from orchestrator.task_envelope import create_task_envelope, validate_envelope

DEFAULT_RUN_DIR = Path("runs/task-acquisition-hardening-001")


class TaskIntakeService:
    def __init__(self, *, run_dir: str | Path = DEFAULT_RUN_DIR) -> None:
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.audit = AuditLogger(self.run_dir / "audit.jsonl")
        self.envelopes_path = self.run_dir / "task_envelopes.jsonl"

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {
                "source": "mock_user_request",
                "source_type": "user_request",
                "can_create_executable": False,
                "requires_approval": False,
                "mode": "dry_run",
            },
            {
                "source": "mock_approved_task_plan",
                "source_type": "approved_task_plan",
                "can_create_executable": True,
                "requires_approval": True,
                "mode": "dry_run",
            },
            {
                "source": "mock_approved_backlog_proposal",
                "source_type": "approved_proposal",
                "can_create_executable": True,
                "requires_approval": True,
                "mode": "dry_run",
            },
            {
                "source": "mock_daily_research_job",
                "source_type": "daily_research",
                "can_create_executable": False,
                "requires_approval": False,
                "mode": "dry_run",
            },
            {
                "source": "mock_workbench_manual_action",
                "source_type": "workbench_action",
                "can_create_executable": False,
                "requires_approval": True,
                "mode": "dry_run",
            },
            {
                "source": "mock_retry_failed_task",
                "source_type": "retry",
                "can_create_executable": False,
                "requires_approval": False,
                "mode": "dry_run",
            },
        ]

    def normalize(self, source: str) -> dict[str, Any]:
        envelope = self._source_to_envelope(source)
        errors = validate_envelope(envelope)
        if errors:
            envelope["queue_state"] = "blocked"
            envelope["permission_state"] = "blocked"
            envelope["validation_errors"] = errors
        self._append_envelope(envelope)
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_source_detected",
            actor="orchestrator.task_intake",
            payload={"source": source, "source_type": envelope["source_type"]},
        )
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_normalized",
            actor="orchestrator.task_intake",
            payload={"task_envelope_id": envelope["task_envelope_id"], "task_id": envelope["task_id"]},
        )
        return envelope

    def normalize_all(self) -> list[dict[str, Any]]:
        return [self.normalize(item["source"]) for item in self.list_sources()]

    def validate(self) -> dict[str, Any]:
        sources = self.list_sources()
        errors: list[str] = []
        if len(sources) < 6:
            errors.append("expected at least six task sources")
        seen = {item["source_type"] for item in sources}
        for expected in (
            "user_request",
            "approved_task_plan",
            "approved_proposal",
            "daily_research",
            "workbench_action",
            "retry",
        ):
            if expected not in seen:
                errors.append(f"missing source type: {expected}")
        envelopes = self.list_envelopes()
        for envelope in envelopes:
            errors.extend(f"{envelope.get('task_id')}: {error}" for error in validate_envelope(envelope))
        return {
            "ok": not errors,
            "source_count": len(sources),
            "envelope_count": len(envelopes),
            "sources": sources,
            "errors": errors,
        }

    def list_envelopes(self) -> list[dict[str, Any]]:
        if not self.envelopes_path.exists():
            return []
        rows = []
        for line in self.envelopes_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def get_envelope(self, envelope_id: str) -> dict[str, Any] | None:
        for envelope in reversed(self.list_envelopes()):
            if envelope.get("task_envelope_id") == envelope_id:
                return envelope
        return None

    def _append_envelope(self, envelope: dict[str, Any]) -> None:
        with self.envelopes_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(envelope, ensure_ascii=False) + "\n")

    def _source_to_envelope(self, source: str) -> dict[str, Any]:
        common = {
            "project_id": "control_layer",
            "request_id": "task-acquisition-hardening-001",
            "mode": "dry_run",
            "executor_type": "mock",
            "allowed_files": ["runs/task-acquisition-hardening-001/mock_output.md"],
            "forbidden_files": [".env", ".env.*", "*secret*", "*token*", "*credential*", "*private*"],
        }
        if source == "mock_user_request":
            return create_task_envelope(
                source_type="user_request",
                source_id=source,
                task_id="mock-user-request-001",
                approval_state="not_required",
                permission_state="passed",
                **common,
            )
        if source == "mock_approved_task_plan":
            return create_task_envelope(
                source_type="approved_task_plan",
                source_id=source,
                project_id="bytedance_comp",
                task_id="mock-approved-task-plan-001",
                approval_state="approved",
                permission_state="passed",
                **{key: value for key, value in common.items() if key != "project_id"},
            )
        if source == "mock_approved_backlog_proposal":
            return create_task_envelope(
                source_type="approved_proposal",
                source_id=source,
                task_id="mock-approved-proposal-001",
                approval_state="approved",
                permission_state="passed",
                **common,
            )
        if source == "mock_daily_research_job":
            return create_task_envelope(
                source_type="daily_research",
                source_id="architecture_self_upgrade_daily",
                task_id="mock-daily-research-001",
                approval_state="not_required",
                permission_state="blocked",
                queue_state="blocked",
                **common,
            )
        if source == "mock_workbench_manual_action":
            return create_task_envelope(
                source_type="workbench_action",
                source_id=source,
                task_id="mock-workbench-action-001",
                approval_state="pending",
                permission_state="ask",
                queue_state="blocked",
                **common,
            )
        if source == "mock_retry_failed_task":
            return create_task_envelope(
                source_type="retry",
                source_id=source,
                task_id="mock-retry-failed-task-001",
                approval_state="not_required",
                permission_state="passed",
                retry_count=1,
                max_retries=2,
                **common,
            )
        raise KeyError(f"unknown task source: {source}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize task sources into dry-run task envelopes.")
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list-sources")
    sub.add_parser("validate")
    normalize = sub.add_parser("normalize")
    normalize.add_argument("--source", required=True)
    normalize_all = sub.add_parser("normalize-all")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    service = TaskIntakeService(run_dir=args.run_dir)
    if args.command == "list-sources":
        print(json.dumps(service.list_sources(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(service.validate(), ensure_ascii=False, indent=2))
        return
    if args.command == "normalize":
        print(json.dumps(service.normalize(args.source), ensure_ascii=False, indent=2))
        return
    if args.command == "normalize-all":
        print(json.dumps(service.normalize_all(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
