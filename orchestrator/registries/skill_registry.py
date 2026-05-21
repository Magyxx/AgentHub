from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

RiskLevel = Literal["low", "medium", "high"]
SkillStatus = Literal["draft", "disabled", "enabled", "archived"]
SkillScope = Literal["control_layer", "project", "business_repo"]
SkillLoadPolicy = Literal["manual", "on_demand", "disabled"]

DEFAULT_SKILL_PERMISSIONS: dict[str, bool] = {
    "can_read_context": True,
    "can_generate_artifact": True,
    "can_generate_proposal": True,
    "can_generate_executable_task_plan": False,
    "can_modify_code": False,
    "can_call_executor": False,
    "can_approve": False,
    "can_auto_enable": False,
}


@dataclass(frozen=True)
class SkillProfile:
    skill_id: str
    name: str
    purpose: str
    source_path: str = ""
    status: SkillStatus = "draft"
    scope: SkillScope = "control_layer"
    risk_level: RiskLevel = "low"
    load_policy: SkillLoadPolicy = "manual"
    allowed_projects: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    permissions: dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_SKILL_PERMISSIONS))
    requires_approval_for_enable: bool = True

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SkillProfile":
        permissions = dict(DEFAULT_SKILL_PERMISSIONS)
        if isinstance(payload.get("permissions"), dict):
            permissions.update({key: bool(value) for key, value in payload["permissions"].items()})
        return cls(
            skill_id=str(payload["skill_id"]),
            name=str(payload["name"]),
            purpose=str(payload["purpose"]),
            source_path=str(payload.get("source_path", "")),
            status=payload.get("status", "draft"),
            scope=payload.get("scope", "control_layer"),
            risk_level=payload.get("risk_level", "low"),
            load_policy=payload.get("load_policy", "manual"),
            allowed_projects=tuple(str(item) for item in payload.get("allowed_projects", [])),
            tags=tuple(str(item) for item in payload.get("tags", [])),
            permissions=permissions,
            requires_approval_for_enable=bool(payload.get("requires_approval_for_enable", True)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "purpose": self.purpose,
            "source_path": self.source_path,
            "status": self.status,
            "scope": self.scope,
            "risk_level": self.risk_level,
            "load_policy": self.load_policy,
            "allowed_projects": list(self.allowed_projects),
            "tags": list(self.tags),
            "permissions": dict(self.permissions),
            "requires_approval_for_enable": self.requires_approval_for_enable,
        }


@dataclass
class SkillRegistry:
    skills: dict[str, SkillProfile] = field(default_factory=dict)

    def register(self, profile: SkillProfile) -> None:
        self.skills[profile.skill_id] = profile

    def get(self, skill_id: str) -> SkillProfile:
        if skill_id not in self.skills:
            raise KeyError(f"skill not registered: {skill_id}")
        return self.skills[skill_id]

    def names(self) -> list[str]:
        return sorted(self.skills)

    def describe(self) -> list[dict[str, Any]]:
        return [self.skills[name].to_dict() for name in self.names()]

    def load_directory(self, directory: str | Path) -> None:
        root = Path(directory)
        if not root.exists():
            return
        for path in sorted(root.glob("*.json")):
            self.register(SkillProfile.from_dict(json.loads(path.read_text(encoding="utf-8"))))

    def enabled_for_project(self, project_id: str) -> list[SkillProfile]:
        return [
            profile
            for profile in self.skills.values()
            if profile.status == "enabled"
            and (not profile.allowed_projects or project_id in profile.allowed_projects)
        ]


def default_skill_registry() -> SkillRegistry:
    registry = SkillRegistry()
    for profile in _default_control_layer_skill_profiles():
        registry.register(profile)
    registry.load_directory("projects/control_layer/skills")
    return registry


def _default_control_layer_skill_profiles() -> tuple[SkillProfile, ...]:
    return (
        SkillProfile(
            skill_id="project_onboarding_shadow_gate",
            name="Project Onboarding Shadow Gate",
            purpose="Run read-only project onboarding checks and produce audit artifacts.",
            source_path="orchestrator/project_onboarding.py",
            risk_level="medium",
            allowed_projects=("control_layer", "jiyuju", "bytedance_comp"),
            tags=("onboarding", "audit", "shadow"),
        ),
        SkillProfile(
            skill_id="artifact_review_hub",
            name="Artifact Review Hub",
            purpose="List, show, and route long-lived Pro artifacts into backlog review.",
            source_path="orchestrator/artifact_review.py",
            risk_level="medium",
            allowed_projects=("control_layer",),
            tags=("artifact", "review", "backlog"),
        ),
        SkillProfile(
            skill_id="architecture_backlog_triage",
            name="Architecture Backlog Triage",
            purpose="Track self-upgrade suggestions as JSONL backlog records.",
            source_path="orchestrator/architecture_backlog.py",
            risk_level="medium",
            allowed_projects=("control_layer",),
            tags=("architecture", "backlog", "approval"),
        ),
        SkillProfile(
            skill_id="jiyuju_path_confirmation",
            name="Jiyuju Path Confirmation",
            purpose="Read-only confirmation of jiyuju repository paths before task execution.",
            source_path="runs/jiyuju-skill-governance-001/path_confirmation_report.json",
            risk_level="low",
            allowed_projects=("jiyuju",),
            tags=("jiyuju", "path-confirmation", "read-only"),
        ),
        SkillProfile(
            skill_id="task_plan_draft_reviewer",
            name="Task Plan Draft Reviewer",
            purpose="Review draft task plans for allowed_files, approval, and scope risks.",
            source_path="runs/jiyuju-skill-governance-001/task_plan.revised.draft.json",
            risk_level="medium",
            allowed_projects=("control_layer", "jiyuju", "bytedance_comp"),
            tags=("task-plan", "draft", "review"),
        ),
        SkillProfile(
            skill_id="skill_governance_packager",
            name="Skill Governance Packager",
            purpose="Package local control-layer skill drafts without enabling business execution.",
            source_path="orchestrator/skill_governance.py",
            risk_level="high",
            allowed_projects=("control_layer",),
            tags=("skills", "governance", "registry"),
        ),
    )
