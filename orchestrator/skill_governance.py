from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any, Literal

from orchestrator.permissions import PermissionDecision, PermissionPolicy, load_permission_policy
from orchestrator.registries.skill_registry import SkillProfile, SkillRegistry, default_skill_registry

SkillAction = Literal[
    "install",
    "package",
    "enable",
    "execute",
    "call_executor",
    "modify_business_code",
    "generate_executable_task_plan",
    "approve",
]

_DENIED_PERMISSION_BY_ACTION = {
    "execute": "can_execute",
    "call_executor": "can_call_executor",
    "modify_business_code": "can_modify_code",
    "generate_executable_task_plan": "can_generate_executable_task_plan",
    "approve": "can_approve",
}


@dataclass
class SkillGovernance:
    registry: SkillRegistry
    policy: PermissionPolicy

    def evaluate(
        self,
        skill_id: str,
        action: SkillAction,
        *,
        project_id: str = "control_layer",
        user_approved: bool = False,
    ) -> dict[str, Any]:
        profile = self.registry.get(skill_id)
        reasons: list[str] = []

        if profile.allowed_projects and project_id not in profile.allowed_projects:
            return _decision("deny", profile, action, ["skill is not allowed for this project"])

        policy_decision = _skill_policy_decision(self.policy, action)
        if policy_decision == "deny":
            return _decision("deny", profile, action, [f"permission policy denies skill action: {action}"])

        blocked_permission = _DENIED_PERMISSION_BY_ACTION.get(action)
        if blocked_permission and not profile.permissions.get(blocked_permission, False):
            return _decision("deny", profile, action, [f"skill permission denies {blocked_permission}"])

        if action == "execute" and profile.status != "enabled":
            return _decision("deny", profile, action, ["draft or disabled skills cannot execute"])

        if action == "enable":
            if profile.status == "enabled":
                return _decision("allow", profile, action, ["skill is already enabled"])
            if profile.permissions.get("can_auto_enable", False):
                return _decision("allow", profile, action, ["skill explicitly allows auto enable"])
            if profile.requires_approval_for_enable and not user_approved:
                reasons.append("skill enable requires user approval")
                return _decision("ask", profile, action, reasons, approval_required=True)
            return _decision("allow", profile, action, ["user approval was supplied"])

        if policy_decision == "ask":
            return _decision("ask", profile, action, [f"permission policy asks for skill action: {action}"], approval_required=True)

        if profile.risk_level == "high" and action in {"install", "package"} and not user_approved:
            return _decision("ask", profile, action, ["high risk skill packaging requires approval"], approval_required=True)

        return _decision("allow", profile, action, reasons or ["skill action is allowed by registry and policy"])

    def validate_manifest(self) -> dict[str, Any]:
        violations: list[dict[str, str]] = []
        for profile in self.registry.describe():
            permissions = profile.get("permissions", {})
            if profile.get("status") == "enabled":
                violations.append({"skill_id": profile["skill_id"], "reason": "skill drafts must not be enabled by default"})
            for key in ("can_generate_executable_task_plan", "can_modify_code", "can_call_executor", "can_approve", "can_auto_enable"):
                if permissions.get(key):
                    violations.append({"skill_id": profile["skill_id"], "reason": f"{key} must be false for draft skills"})
        return {
            "ok": not violations,
            "skill_count": len(self.registry.describe()),
            "violations": violations,
        }


def default_skill_governance(policy_path: str | None = None) -> SkillGovernance:
    return SkillGovernance(default_skill_registry(), load_permission_policy(policy_path))


def _skill_policy_decision(policy: PermissionPolicy, action: str) -> PermissionDecision:
    rules = policy.get("skills", {})  # type: ignore[assignment]
    if isinstance(rules, dict):
        value = rules.get(action) or rules.get("default")
        if value in {"allow", "ask", "deny"}:
            return value
    return "ask"


def _decision(
    decision: PermissionDecision,
    profile: SkillProfile,
    action: str,
    reasons: list[str],
    *,
    approval_required: bool = False,
) -> dict[str, Any]:
    return {
        "skill_id": profile.skill_id,
        "action": action,
        "decision": decision,
        "approval_required": approval_required or decision == "ask",
        "status": profile.status,
        "risk_level": profile.risk_level,
        "reasons": reasons,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Govern local control-layer skill drafts.")
    parser.add_argument("--policy", default="")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list")
    sub.add_parser("validate")

    evaluate = sub.add_parser("evaluate")
    evaluate.add_argument("skill_id")
    evaluate.add_argument("action")
    evaluate.add_argument("--project", default="control_layer")
    evaluate.add_argument("--user-approved", action="store_true")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    governance = default_skill_governance(args.policy or None)
    if args.command == "list":
        print(json.dumps(governance.registry.describe(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(governance.validate_manifest(), ensure_ascii=False, indent=2))
        return
    if args.command == "evaluate":
        print(
            json.dumps(
                governance.evaluate(
                    args.skill_id,
                    args.action,
                    project_id=args.project,
                    user_approved=args.user_approved,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
