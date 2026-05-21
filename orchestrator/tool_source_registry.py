from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any, Literal

RiskLevel = Literal["low", "medium", "high"]
ToolMode = Literal["dry_run", "fixture", "real_tool_request", "real_tool", "manual", "disabled"]
PermissionAction = Literal["allow", "ask", "deny"]


@dataclass(frozen=True)
class ToolSource:
    source_id: str
    source_type: str
    risk_level: RiskLevel
    requires_permission: bool
    requires_network: bool
    supports_cache: bool
    supports_dedup: bool
    allowed_agents: tuple[str, ...]
    default_mode: ToolMode
    permission_action: PermissionAction
    purpose: str = ""
    auth_source: str = "none"
    supports_repo_read: bool = False
    supports_public_search: bool = False
    real_tool_requires_approval: bool = True
    deprecated: bool = False
    replacement: tuple[str, ...] = ()
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "risk_level": self.risk_level,
            "requires_permission": self.requires_permission,
            "requires_network": self.requires_network,
            "supports_cache": self.supports_cache,
            "supports_dedup": self.supports_dedup,
            "allowed_agents": list(self.allowed_agents),
            "default_mode": self.default_mode,
            "permission_action": self.permission_action,
            "purpose": self.purpose,
            "auth_source": self.auth_source,
            "supports_repo_read": self.supports_repo_read,
            "supports_public_search": self.supports_public_search,
            "real_tool_requires_approval": self.real_tool_requires_approval,
            "deprecated": self.deprecated,
            "replacement": list(self.replacement),
            "reason": self.reason,
        }


class ToolSourceRegistry:
    def __init__(self, sources: list[ToolSource] | None = None) -> None:
        self.sources = {source.source_id: source for source in (sources or default_sources())}

    def list(self) -> list[dict[str, Any]]:
        return [self.sources[key].to_dict() for key in sorted(self.sources)]

    def get(self, source_id: str) -> ToolSource:
        if source_id not in self.sources:
            raise KeyError(f"tool source not registered: {source_id}")
        return self.sources[source_id]

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        for source in self.sources.values():
            if source.default_mode == "real_tool" and source.permission_action != "ask":
                errors.append(f"{source.source_id}: real_tool default must ask")
            if source.default_mode == "real_tool_request" and source.permission_action not in {"ask", "allow"}:
                errors.append(f"{source.source_id}: real_tool_request must be ask or allow")
            if source.default_mode == "disabled" and source.permission_action != "deny":
                errors.append(f"{source.source_id}: disabled source must deny by default")
            if source.risk_level == "high" and not source.requires_permission:
                errors.append(f"{source.source_id}: high risk source must require permission")
            if source.source_id == "dry_run_source" and source.permission_action != "allow":
                errors.append("dry_run_source must be allow")
            if source.source_id == "manual_source" and source.requires_network:
                errors.append("manual_source must not require network")
            if source.deprecated:
                missing = [item for item in source.replacement if item not in self.sources]
                if missing:
                    errors.append(f"{source.source_id}: deprecated replacement missing {missing}")
            if source.source_id == "github_public_search" and not source.supports_public_search:
                errors.append("github_public_search must support public search")
            if source.source_id == "github_repo_read" and not source.supports_repo_read:
                errors.append("github_repo_read must support repo read")
        return {"ok": not errors, "source_count": len(self.sources), "errors": errors}


def default_sources() -> list[ToolSource]:
    research_agents = ("architecture_self_upgrade_scout", "ai_breakthrough_scout", "ai_tech_scout")
    return [
        ToolSource(
            source_id="github_repo_read",
            source_type="external_tool",
            risk_level="medium",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="real_tool_request",
            permission_action="ask",
            purpose="读取用户已授权仓库中的代码、README、文档或文件结构",
            auth_source="chatgpt_or_codex_github_connector",
            supports_repo_read=True,
            supports_public_search=False,
            real_tool_requires_approval=True,
        ),
        ToolSource(
            source_id="github_public_search",
            source_type="external_tool",
            risk_level="medium",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="real_tool_request",
            permission_action="ask",
            purpose="搜索公开 GitHub 项目和仓库",
            auth_source="github_api_token_or_external_search",
            supports_repo_read=False,
            supports_public_search=True,
            real_tool_requires_approval=True,
        ),
        ToolSource(
            source_id="github_pr_review",
            source_type="external_tool",
            risk_level="high",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=False,
            allowed_agents=(),
            default_mode="disabled",
            permission_action="deny",
            purpose="对 GitHub PR 做 Codex review 或评论",
            auth_source="codex_github_pr_integration",
            supports_repo_read=True,
            supports_public_search=False,
            real_tool_requires_approval=True,
        ),
        ToolSource(
            source_id="github_action_codex",
            source_type="external_tool",
            risk_level="high",
            requires_permission=True,
            requires_network=True,
            supports_cache=False,
            supports_dedup=False,
            allowed_agents=(),
            default_mode="disabled",
            permission_action="deny",
            purpose="在 GitHub Actions 中运行 Codex 自动化",
            auth_source="github_actions_secret",
            supports_repo_read=True,
            supports_public_search=False,
            real_tool_requires_approval=True,
        ),
        ToolSource(
            source_id="github_search",
            source_type="external_tool",
            risk_level="medium",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="disabled",
            permission_action="deny",
            purpose="Deprecated ambiguous GitHub source",
            auth_source="ambiguous",
            supports_repo_read=False,
            supports_public_search=False,
            real_tool_requires_approval=True,
            deprecated=True,
            replacement=("github_repo_read", "github_public_search"),
            reason="Ambiguous between connected repo read and public GitHub search",
        ),
        ToolSource(
            source_id="web_search",
            source_type="external_tool",
            risk_level="medium",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="dry_run",
            permission_action="ask",
        ),
        ToolSource(
            source_id="arxiv_search",
            source_type="external_tool",
            risk_level="low",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=("ai_breakthrough_scout", "ai_tech_scout"),
            default_mode="dry_run",
            permission_action="ask",
        ),
        ToolSource(
            source_id="hn_search",
            source_type="external_tool",
            risk_level="medium",
            requires_permission=True,
            requires_network=True,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="dry_run",
            permission_action="ask",
        ),
        ToolSource(
            source_id="manual_source",
            source_type="manual",
            risk_level="low",
            requires_permission=False,
            requires_network=False,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="manual",
            permission_action="allow",
        ),
        ToolSource(
            source_id="dry_run_source",
            source_type="dry_run",
            risk_level="low",
            requires_permission=False,
            requires_network=False,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="dry_run",
            permission_action="allow",
        ),
        ToolSource(
            source_id="fixture_source",
            source_type="fixture",
            risk_level="low",
            requires_permission=False,
            requires_network=False,
            supports_cache=True,
            supports_dedup=True,
            allowed_agents=research_agents,
            default_mode="fixture",
            permission_action="allow",
        ),
    ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="List and validate external tool sources.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    show = sub.add_parser("show")
    show.add_argument("source_id")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    registry = ToolSourceRegistry()
    if args.command == "list":
        print(json.dumps(registry.list(), ensure_ascii=False, indent=2))
        return
    if args.command == "show":
        try:
            print(json.dumps(registry.get(args.source_id).to_dict(), ensure_ascii=False, indent=2))
        except KeyError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(registry.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
