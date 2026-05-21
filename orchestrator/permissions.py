from __future__ import annotations

import fnmatch
import json
from pathlib import Path
from typing import Any, Literal, TypedDict

PermissionDecision = Literal["allow", "ask", "deny"]
PermissionCategory = Literal["read", "edit", "bash", "mcp", "external_directory"]

DECISION_RANK: dict[PermissionDecision, int] = {
    "allow": 0,
    "ask": 1,
    "deny": 2,
}


class PermissionPolicy(TypedDict, total=False):
    policy_id: str
    description: str
    default_decision: PermissionDecision
    read: dict[str, PermissionDecision]
    edit: dict[str, PermissionDecision]
    bash: dict[str, PermissionDecision]
    mcp: dict[str, PermissionDecision]
    external_directory: dict[str, PermissionDecision]
    pro_agents: dict[str, bool]
    skills: dict[str, PermissionDecision]


DEFAULT_PERMISSION_POLICY: PermissionPolicy = {
    "policy_id": "default-control-plane-policy",
    "description": "Safe local defaults for the control layer.",
    "default_decision": "ask",
    "read": {
        "*": "allow",
        ".env": "deny",
        ".env.*": "deny",
        "**/.env": "deny",
        "**/.env.*": "deny",
        "**/*secret*": "deny",
        "**/secrets.*": "deny",
        "project.private.config.json": "deny",
    },
    "edit": {
        "allowed_files": "allow",
        "outside_allowed_files": "deny",
        ".env": "deny",
        ".env.*": "deny",
        "**/.env": "deny",
        "**/.env.*": "deny",
        "**/*secret*": "deny",
        "**/secrets.*": "deny",
        "project.private.config.json": "deny",
    },
    "bash": {
        "git status*": "allow",
        "python -m unittest*": "allow",
        "pytest*": "allow",
        "rm *": "ask",
        "del *": "ask",
        "Remove-Item*": "ask",
        "git reset*": "ask",
        "git commit*": "ask",
        "git push*": "ask",
    },
    "mcp": {
        "db_read.*": "allow",
        "db_write.*": "ask",
        "feishu.submit_approved_records_to_main_table": "ask",
        "merge_to_main": "ask",
    },
    "external_directory": {
        "*": "ask",
    },
    "pro_agents": {
        "can_generate_artifact": True,
        "can_generate_proposal": True,
        "can_generate_executable_task_plan": False,
        "can_modify_code": False,
        "can_call_executor": False,
        "can_approve": False,
    },
    "skills": {
        "default": "ask",
        "install": "ask",
        "package": "ask",
        "enable": "ask",
        "execute": "deny",
        "call_executor": "deny",
        "modify_business_code": "deny",
        "generate_executable_task_plan": "deny",
        "approve": "deny",
        "auto_enable": "deny",
    },
}


def load_permission_policy(path: str | Path | None = None) -> PermissionPolicy:
    if path is None:
        return dict(DEFAULT_PERMISSION_POLICY)
    loaded = json.loads(Path(path).read_text(encoding="utf-8"))
    return merge_permission_policy(loaded)


def merge_permission_policy(policy: dict[str, Any] | None) -> PermissionPolicy:
    merged: PermissionPolicy = {
        "policy_id": DEFAULT_PERMISSION_POLICY["policy_id"],
        "description": DEFAULT_PERMISSION_POLICY["description"],
        "default_decision": DEFAULT_PERMISSION_POLICY["default_decision"],
        "read": dict(DEFAULT_PERMISSION_POLICY["read"]),
        "edit": dict(DEFAULT_PERMISSION_POLICY["edit"]),
        "bash": dict(DEFAULT_PERMISSION_POLICY["bash"]),
        "mcp": dict(DEFAULT_PERMISSION_POLICY["mcp"]),
        "external_directory": dict(DEFAULT_PERMISSION_POLICY["external_directory"]),
        "pro_agents": dict(DEFAULT_PERMISSION_POLICY["pro_agents"]),
        "skills": dict(DEFAULT_PERMISSION_POLICY["skills"]),
    }
    if not policy:
        return merged
    for key in ("policy_id", "description", "default_decision"):
        if key in policy:
            merged[key] = policy[key]
    for category in ("read", "edit", "bash", "mcp", "external_directory", "pro_agents", "skills"):
        if isinstance(policy.get(category), dict):
            merged[category].update(policy[category])  # type: ignore[index]
    return merged


class PermissionEngine:
    """Evaluate allow / ask / deny rules outside model prompts."""

    def __init__(
        self,
        policy: PermissionPolicy | None = None,
        *,
        workspace_root: str | Path = ".",
    ) -> None:
        self.policy = merge_permission_policy(policy)
        self.workspace_root = Path(workspace_root).resolve()

    def decide(
        self,
        category: PermissionCategory,
        target: str,
        *,
        allowed_files: list[str] | None = None,
    ) -> PermissionDecision:
        normalized = _normalize_target(target)
        if category == "edit":
            allowed_edit = self._is_allowed_edit_target(normalized, allowed_files or [])
            if not allowed_edit:
                return "deny"
            rules = self.policy.get("edit", {})
            default_edit: PermissionDecision = "allow"
            if isinstance(rules, dict):
                default_edit = rules.get("allowed_files", "allow")
            return _match_decision(
                rules if isinstance(rules, dict) else {},
                normalized,
                default=default_edit,
            )
        if category == "external_directory":
            return self._decide_external_directory(target)
        rules = self.policy.get(category, {})  # type: ignore[arg-type]
        return _match_decision(
            rules if isinstance(rules, dict) else {},
            normalized,
            default=self.policy.get("default_decision", "ask"),
        )

    def can_read(self, path: str | Path) -> PermissionDecision:
        return self.decide("read", str(path))

    def can_edit(self, path: str | Path, *, allowed_files: list[str]) -> PermissionDecision:
        return self.decide("edit", str(path), allowed_files=allowed_files)

    def can_run_bash(self, command: str) -> PermissionDecision:
        return self.decide("bash", command)

    def can_call_mcp(self, tool_name: str) -> PermissionDecision:
        return self.decide("mcp", tool_name)

    def can_access_external_directory(self, path: str | Path) -> PermissionDecision:
        return self.decide("external_directory", str(path))

    def _is_allowed_edit_target(self, target: str, allowed_files: list[str]) -> bool:
        if not allowed_files:
            return False
        return any(_pattern_matches(_normalize_target(pattern), target) for pattern in allowed_files)

    def _decide_external_directory(self, target: str) -> PermissionDecision:
        path = Path(target)
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path.absolute()
        if _is_relative_to(resolved, self.workspace_root):
            return "allow"
        rules = self.policy.get("external_directory", {})
        return _match_decision(
            rules if isinstance(rules, dict) else {},
            _normalize_target(str(path)),
            default="ask",
        )


def _match_decision(
    rules: dict[str, PermissionDecision],
    target: str,
    *,
    default: PermissionDecision,
) -> PermissionDecision:
    matches: list[tuple[int, int, PermissionDecision]] = []
    for pattern, decision in rules.items():
        if pattern == "default":
            continue
        normalized_pattern = _normalize_target(pattern)
        if _pattern_matches(normalized_pattern, target):
            matches.append((len(normalized_pattern), DECISION_RANK[decision], decision))
    if not matches:
        return rules.get("default", default)
    matches.sort(reverse=True)
    return matches[0][2]


def _pattern_matches(pattern: str, target: str) -> bool:
    return pattern == target or fnmatch.fnmatchcase(target, pattern)


def _normalize_target(value: str) -> str:
    return value.replace("\\", "/").strip()


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True
