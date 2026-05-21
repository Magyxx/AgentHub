from __future__ import annotations

from uuid import uuid4

from orchestrator.audit import utc_now
from orchestrator.state import ApprovalRequest


def create_approval(
    task_id: str,
    action: str,
    reason: str,
    request_id: str | None = None,
) -> ApprovalRequest:
    approval: ApprovalRequest = {
        "approval_id": str(uuid4()),
        "task_id": task_id,
        "action": action,
        "reason": reason,
        "status": "pending",
        "created_at": utc_now(),
    }
    if request_id:
        approval["request_id"] = request_id
    return approval


def requires_approval(action: str) -> bool:
    high_risk = {
        "db_write",
        "apply_migration",
        "merge_to_main",
        "submit_feishu_main_table",
        "rollback",
        "danger_full_access",
    }
    return action in high_risk
