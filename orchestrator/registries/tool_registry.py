from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from orchestrator.external_tools import ExternalToolRegistry

RiskLevel = Literal["low", "medium", "high"]
LoadPolicy = Literal["default", "on_demand", "restricted"]


@dataclass(frozen=True)
class ToolProfile:
    tool_name: str
    purpose: str
    risk_level: RiskLevel = "low"
    context_cost: str = "low"
    load_policy: LoadPolicy = "on_demand"
    allowed_agents: tuple[str, ...] = ()


@dataclass
class ToolRegistry:
    tools: dict[str, ToolProfile] = field(default_factory=dict)

    def register(self, profile: ToolProfile) -> None:
        self.tools[profile.tool_name] = profile

    def get(self, tool_name: str) -> ToolProfile:
        if tool_name not in self.tools:
            raise KeyError(f"tool not registered: {tool_name}")
        return self.tools[tool_name]

    def allowed_for_agent(self, tool_name: str, agent_id: str) -> bool:
        profile = self.get(tool_name)
        return not profile.allowed_agents or agent_id in profile.allowed_agents

    def describe(self) -> list[dict[str, object]]:
        return [
            {
                "tool_name": item.tool_name,
                "purpose": item.purpose,
                "risk_level": item.risk_level,
                "context_cost": item.context_cost,
                "load_policy": item.load_policy,
                "allowed_agents": list(item.allowed_agents),
            }
            for item in self.tools.values()
        ]


def default_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for spec in ExternalToolRegistry().describe():
        name = str(spec["name"])
        allowed_agents: tuple[str, ...] = ()
        context_cost = "medium"
        if name in {"github_repo_search", "github_repo_fetch", "github_readme_fetch"}:
            allowed_agents = ("similar_project_scout", "architecture_self_upgrade_scout", "ai_tech_scout")
        if name == "arxiv_search":
            allowed_agents = ("ai_breakthrough_scout", "ai_tech_scout")
        if name == "codex_evaluation_handoff":
            context_cost = "low"
        registry.register(
            ToolProfile(
                tool_name=name,
                purpose=str(spec["purpose"]),
                risk_level="low",
                context_cost=context_cost,
                load_policy="on_demand",
                allowed_agents=allowed_agents,
            )
        )
    return registry
