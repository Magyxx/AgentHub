from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from orchestrator.audit import utc_now

SourceType = Literal[
    "user_request",
    "approved_task_plan",
    "approved_proposal",
    "daily_research",
    "workbench_action",
    "retry",
]
TaskMode = Literal["dry_run", "executable"]
ApprovalState = Literal["not_required", "pending", "approved", "rejected"]
PermissionState = Literal["passed", "blocked", "ask"]
QueueState = Literal[
    "not_queued",
    "queued",
    "claimed",
    "running",
    "completed",
    "failed",
    "blocked",
]

BROAD_ALLOWED_FILES = {"*", "**", "./**", ".\\**"}


def create_task_envelope(
    *,
    source_type: SourceType,
    source_id: str,
    project_id: str,
    request_id: str,
    task_id: str,
    mode: TaskMode = "dry_run",
    approval_state: ApprovalState = "not_required",
    permission_state: PermissionState = "passed",
    queue_state: QueueState = "not_queued",
    executor_type: str = "mock",
    allowed_files: list[str] | None = None,
    forbidden_files: list[str] | None = None,
    max_retries: int = 1,
    retry_count: int = 0,
) -> dict[str, Any]:
    return {
        "task_envelope_id": f"env-{uuid4()}",
        "source_type": source_type,
        "source_id": source_id,
        "project_id": project_id,
        "request_id": request_id,
        "task_id": task_id,
        "mode": mode,
        "approval_state": approval_state,
        "permission_state": permission_state,
        "queue_state": queue_state,
        "executor_type": executor_type,
        "allowed_files": allowed_files or [],
        "forbidden_files": forbidden_files or [
            ".env",
            ".env.*",
            "*secret*",
            "*token*",
            "*credential*",
            "*private*",
        ],
        "max_retries": max_retries,
        "retry_count": retry_count,
        "created_at": utc_now(),
        "claimed_by": None,
        "claim_id": None,
        "claim_expires_at": None,
    }


def validate_envelope(envelope: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in (
        "task_envelope_id",
        "source_type",
        "source_id",
        "project_id",
        "request_id",
        "task_id",
        "mode",
        "approval_state",
        "permission_state",
        "queue_state",
        "executor_type",
        "allowed_files",
        "forbidden_files",
        "created_at",
    ):
        if key not in envelope:
            errors.append(f"missing {key}")
    if envelope.get("source_type") == "daily_research" and envelope.get("mode") == "executable":
        errors.append("daily_research cannot create executable envelopes")
    if envelope.get("approval_state") in {"pending", "rejected"} and envelope.get("mode") == "executable":
        errors.append("pending or rejected approval cannot be executable")
    if has_broad_allowed_files(envelope.get("allowed_files", [])):
        errors.append("allowed_files is too broad")
    return errors


def has_broad_allowed_files(allowed_files: list[str]) -> bool:
    normalized = {str(item).replace("\\", "/").strip() for item in allowed_files}
    if normalized & BROAD_ALLOWED_FILES:
        return True
    return any(item.endswith("/**") or item in {"miniprogram/**", "cloudfunctions/**", "database/**"} for item in normalized)


def blocks_execution(envelope: dict[str, Any]) -> bool:
    return (
        envelope.get("mode") == "dry_run"
        or envelope.get("approval_state") != "approved"
        or envelope.get("permission_state") != "passed"
        or envelope.get("source_type") == "daily_research"
        or has_broad_allowed_files(list(envelope.get("allowed_files", [])))
    )
