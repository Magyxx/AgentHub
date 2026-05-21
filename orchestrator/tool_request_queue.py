from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from orchestrator.audit import utc_now

DecisionState = Literal[
    "pending",
    "approved_once",
    "consumed",
    "completed",
    "rejected",
    "deferred",
    "expired",
    "blocked",
]

NON_EXECUTABLE_STATES = {"pending", "rejected", "deferred", "expired", "blocked"}
AUTH_BLOCKING_STATES = {"expired", "missing", "disabled"}


@dataclass(frozen=True)
class ToolRequestQueue:
    path: Path = Path("runs/tool_requests/tool_requests.jsonl")

    def list(self) -> list[dict[str, Any]]:
        latest: dict[str, dict[str, Any]] = {}
        if not self.path.exists():
            return []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            request_id = str(item.get("tool_request_id", ""))
            if request_id:
                latest[request_id] = item
        return sorted(latest.values(), key=lambda item: str(item.get("created_at", "")))

    def pending(self) -> list[dict[str, Any]]:
        return [item for item in self.list() if item.get("decision_state") == "pending"]

    def get(self, tool_request_id: str) -> dict[str, Any] | None:
        for item in self.list():
            if item.get("tool_request_id") == tool_request_id:
                return item
        return None

    def upsert(self, record: dict[str, Any]) -> dict[str, Any]:
        normalized = normalize_request(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(normalized, ensure_ascii=False) + "\n")
        return normalized

    def decide(self, tool_request_id: str, decision: str, *, reason: str = "") -> dict[str, Any]:
        current = self.get(tool_request_id)
        if current is None:
            raise KeyError(f"tool request not found: {tool_request_id}")
        if decision == "approve_once":
            validate_approval(current)
            next_state = "approved_once"
        elif decision == "reject":
            next_state = "rejected"
        elif decision == "defer":
            next_state = "deferred"
        else:
            raise ValueError(f"unsupported decision: {decision}")
        updated = dict(current)
        updated["decision_state"] = next_state
        updated["decision_at"] = utc_now()
        updated["decision_reason"] = reason or decision
        return self.upsert(updated)

    def can_execute(self, tool_request_id: str) -> dict[str, Any]:
        current = self.get(tool_request_id)
        if current is None:
            return {"allowed": False, "reason": "request not found"}
        state = str(current.get("decision_state", "pending"))
        if state in NON_EXECUTABLE_STATES:
            return {"allowed": False, "reason": f"{state} request cannot execute"}
        if state != "approved_once":
            return {"allowed": False, "reason": f"{state} is not executable"}
        if current.get("consumed_at"):
            return {"allowed": False, "reason": "approved_once request already consumed"}
        return {"allowed": True, "reason": "approved_once request can be consumed once"}

    def consume_once(self, tool_request_id: str) -> dict[str, Any]:
        check = self.can_execute(tool_request_id)
        if not check["allowed"]:
            raise PermissionError(check["reason"])
        current = self.get(tool_request_id)
        assert current is not None
        updated = dict(current)
        updated["decision_state"] = "consumed"
        updated["consumed_at"] = utc_now()
        updated["decision_reason"] = "approved_once consumed"
        return self.upsert(updated)

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        for item in self.list():
            request_id = str(item.get("tool_request_id", ""))
            state = str(item.get("decision_state", ""))
            if state not in {
                "pending",
                "approved_once",
                "consumed",
                "completed",
                "rejected",
                "deferred",
                "expired",
                "blocked",
            }:
                errors.append(f"{request_id}: unsupported decision_state {state}")
            if state == "approved_once":
                try:
                    validate_approval(item)
                except (PermissionError, ValueError) as exc:
                    errors.append(f"{request_id}: invalid approval: {exc}")
        return {"ok": not errors, "request_count": len(self.list()), "errors": errors}


def normalize_request(record: dict[str, Any]) -> dict[str, Any]:
    now = utc_now()
    return {
        "tool_request_id": str(record.get("tool_request_id") or record.get("request_id")),
        "source_id": str(record.get("source_id") or record.get("tool_name") or "unknown"),
        "request_type": str(record.get("request_type") or record.get("mode") or "real_tool_request"),
        "purpose": str(record.get("purpose") or ""),
        "project_id": str(record.get("project_id") or "control_layer"),
        "risk_level": str(record.get("risk_level") or "medium"),
        "auth_status": str(record.get("auth_status") or "unknown"),
        "decision_state": str(record.get("decision_state") or "pending"),
        "required_user_inputs": list(record.get("required_user_inputs") or []),
        "allowed_outputs": list(record.get("allowed_outputs") or []),
        "forbidden_actions": list(record.get("forbidden_actions") or []),
        "created_at": str(record.get("created_at") or now),
        "expires_at": record.get("expires_at"),
        "decision_at": record.get("decision_at"),
        "decision_reason": record.get("decision_reason"),
        "consumed_at": record.get("consumed_at"),
        "metadata": dict(record.get("metadata") or {}),
    }


def validate_approval(record: dict[str, Any]) -> None:
    auth_status = str(record.get("auth_status", "unknown"))
    if auth_status in AUTH_BLOCKING_STATES:
        raise PermissionError(f"auth_status {auth_status} cannot be approved_once")
    required = [item for item in record.get("required_user_inputs", []) if item]
    if required:
        raise PermissionError(f"missing required user inputs: {', '.join(required)}")
    if auth_status == "unknown":
        raise PermissionError("auth_status unknown can remain pending but cannot execute")


def import_existing_requests(queue: ToolRequestQueue) -> list[dict[str, Any]]:
    imported: list[dict[str, Any]] = []
    public_path = Path("runs/real-tool-approval-drill-001/tool_request.json")
    if public_path.exists():
        payload = json.loads(public_path.read_text(encoding="utf-8"))
        imported.append(
            queue.upsert(
                {
                    "tool_request_id": "real-tool-request-001",
                    "source_id": "github_public_search",
                    "request_type": "real_tool_request",
                    "purpose": payload.get("purpose", "public GitHub search"),
                    "project_id": "control_layer",
                    "risk_level": "medium",
                    "auth_status": "expired",
                    "decision_state": "blocked",
                    "required_user_inputs": [],
                    "allowed_outputs": payload.get("allowed_outputs", []),
                    "forbidden_actions": payload.get("forbidden_actions", []),
                    "decision_reason": "token_expired / auth unhealthy",
                    "created_at": payload.get("created_at"),
                }
            )
        )
    repo_path = Path("runs/github-repo-read-gate-001/repo_read_request.json")
    if repo_path.exists():
        payload = json.loads(repo_path.read_text(encoding="utf-8"))
        imported.append(
            queue.upsert(
                {
                    "tool_request_id": "github-repo-read-request-001",
                    "source_id": "github_repo_read",
                    "request_type": "repo_read_request",
                    "purpose": payload.get("purpose", "repo read gate"),
                    "project_id": "control_layer",
                    "risk_level": "medium",
                    "auth_status": "unknown",
                    "decision_state": "pending",
                    "required_user_inputs": ["target_repo", "target_path", "user_decision"],
                    "allowed_outputs": [
                        "tool_result.json",
                        "source_evidence.json",
                        "cache_record.json",
                        "observability_record.json",
                        "codex_evaluation.json",
                        "backlog_candidate.json",
                    ],
                    "forbidden_actions": payload.get("forbidden_actions", []),
                    "created_at": payload.get("created_at"),
                }
            )
        )
    return imported
