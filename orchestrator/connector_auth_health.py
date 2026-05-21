from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from orchestrator.audit import AuditLogger, utc_now

ConnectorHealthStatus = Literal[
    "healthy",
    "unhealthy",
    "unknown",
    "expired",
    "missing",
    "disabled",
    "not_configured",
    "not_required",
]
GateDecision = Literal["allow", "ask", "deny"]


AUTH_FAILURE_CODES = {
    "token_expired",
    "bad_credentials",
    "invalid_token",
    "unauthorized",
    "forbidden",
}

TOOL_CONNECTORS: dict[str, dict[str, Any]] = {
    "github_repo_read": {
        "connector_id": "github",
        "source_id": "github_repo_read",
        "auth_source": "chatgpt_or_codex_github_connector",
        "requires_auth": True,
        "requires_network": True,
        "disabled": False,
        "supports_repo_read": True,
        "supports_public_search": False,
        "user_action": "Confirm the authorized repository connector is available, then request approve_once for repo read.",
    },
    "github_public_search": {
        "connector_id": "github_public_search",
        "source_id": "github_public_search",
        "auth_source": "github_api_token_or_external_search",
        "requires_auth": True,
        "requires_network": True,
        "disabled": False,
        "supports_repo_read": False,
        "supports_public_search": True,
        "legacy_evidence_aliases": ("github_search",),
        "user_action": "Configure public GitHub search credentials or use an approved web_search request.",
    },
    "github_pr_review": {
        "connector_id": "github_pr_review",
        "source_id": "github_pr_review",
        "auth_source": "codex_github_pr_integration",
        "requires_auth": True,
        "requires_network": True,
        "disabled": True,
        "supports_repo_read": True,
        "supports_public_search": False,
        "user_action": "Keep PR review disabled unless explicitly approved for a PR workflow.",
    },
    "github_action_codex": {
        "connector_id": "github_action_codex",
        "source_id": "github_action_codex",
        "auth_source": "github_actions_secret",
        "requires_auth": True,
        "requires_network": True,
        "disabled": True,
        "supports_repo_read": True,
        "supports_public_search": False,
        "user_action": "Keep GitHub Actions Codex disabled for local self-upgrade.",
    },
    "github_search": {
        "connector_id": "github_deprecated",
        "source_id": "github_search",
        "auth_source": "ambiguous",
        "requires_auth": True,
        "requires_network": True,
        "disabled": True,
        "deprecated": True,
        "supports_repo_read": False,
        "supports_public_search": False,
        "replacement": ("github_repo_read", "github_public_search"),
        "user_action": "Do not use deprecated github_search; choose github_repo_read or github_public_search.",
    },
    "web_search": {
        "connector_id": "web",
        "requires_auth": False,
        "requires_network": True,
        "user_action": "Confirm web search permission before real_tool execution.",
    },
    "arxiv_search": {
        "connector_id": "arxiv",
        "requires_auth": False,
        "requires_network": True,
        "user_action": "Confirm arXiv search permission before real_tool execution.",
    },
    "hn_search": {
        "connector_id": "hn",
        "requires_auth": False,
        "requires_network": True,
        "user_action": "Confirm HN/community search permission before real_tool execution.",
    },
}


@dataclass(frozen=True)
class ConnectorAuthHealthGate:
    evidence_path: Path | None = None
    evidence_payload: dict[str, Any] | None = None

    def check_tool(self, tool_name: str, *, mode: str = "real_tool") -> dict[str, Any]:
        connector = TOOL_CONNECTORS.get(tool_name)
        if connector is None:
            return _record(
                tool_name=tool_name,
                source_id=tool_name,
                connector_id="unknown",
                auth_status="not_configured",
                decision="deny" if mode == "real_tool" else "ask",
                reason="tool is not registered in connector auth health gate",
                mode=mode,
                requires_user_action=True,
                user_action="Register the tool connector before real_tool execution.",
                evidence_path=self.evidence_path,
            )
        if connector.get("disabled"):
            return _record(
                tool_name=tool_name,
                source_id=str(connector.get("source_id", tool_name)),
                connector_id=connector["connector_id"],
                auth_status="disabled",
                decision="deny",
                reason="tool source is disabled and cannot be used for new real tool requests",
                mode=mode,
                requires_user_action=True,
                user_action=connector["user_action"],
                evidence_path=self.evidence_path,
                auth_source=str(connector.get("auth_source", "")),
                supports_repo_read=bool(connector.get("supports_repo_read", False)),
                supports_public_search=bool(connector.get("supports_public_search", False)),
            )

        if not connector["requires_auth"]:
            decision: GateDecision = "ask" if mode == "real_tool" else "allow"
            return _record(
                tool_name=tool_name,
                source_id=str(connector.get("source_id", tool_name)),
                connector_id=connector["connector_id"],
                auth_status="not_required",
                decision=decision,
                reason="connector does not require stored auth, but real network execution still needs approval",
                mode=mode,
                requires_user_action=mode == "real_tool",
                user_action=connector["user_action"],
                evidence_path=self.evidence_path,
                auth_source=str(connector.get("auth_source", "none")),
                supports_repo_read=bool(connector.get("supports_repo_read", False)),
                supports_public_search=bool(connector.get("supports_public_search", False)),
            )

        inferred = self.infer_from_evidence(tool_name)
        auth_status = inferred["auth_status"]
        if mode != "real_tool":
            decision = "allow"
            reason = "non-executing mode does not require healthy auth"
        elif auth_status == "healthy":
            decision = "ask"
            reason = "auth appears healthy; real_tool still requires explicit approval"
        elif auth_status in {"expired", "unhealthy", "missing", "disabled", "not_configured"}:
            decision = "deny"
            reason = inferred["reason"]
        else:
            decision = "ask"
            reason = "auth health is unknown; perform connector health check before real_tool execution"

        return _record(
            tool_name=tool_name,
            source_id=str(connector.get("source_id", tool_name)),
            connector_id=connector["connector_id"],
            auth_status=auth_status,
            decision=decision,
            reason=reason,
            mode=mode,
            requires_user_action=decision != "allow",
            user_action=connector["user_action"] if decision != "allow" else "None",
            evidence_path=self.evidence_path,
            auth_source=str(connector.get("auth_source", "")),
            supports_repo_read=bool(connector.get("supports_repo_read", False)),
            supports_public_search=bool(connector.get("supports_public_search", False)),
            last_failure_code=inferred.get("last_failure_code"),
            last_failure_status=inferred.get("last_failure_status"),
            staleness=inferred.get("staleness", "unknown"),
            health_status_source=inferred.get("health_status_source", "previous_tool_failure"),
        )

    def infer_from_evidence(self, tool_name: str) -> dict[str, Any]:
        if self.evidence_payload is not None:
            payload = self.evidence_payload
        elif self.evidence_path is None or not self.evidence_path.exists():
            return {
                "auth_status": "unknown",
                "reason": "no connector health evidence is available",
                "staleness": "unknown",
                "health_status_source": "missing",
            }
        else:
            try:
                payload = json.loads(self.evidence_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                return {
                    "auth_status": "unknown",
                    "reason": f"connector health evidence is not valid JSON: {exc}",
                    "staleness": "unknown",
                    "health_status_source": "invalid_evidence",
                }
        connector = TOOL_CONNECTORS.get(tool_name, {})
        aliases = set(connector.get("legacy_evidence_aliases", ()))
        payload_tool_name = str(payload.get("tool_name", ""))
        if payload_tool_name != tool_name and payload_tool_name not in aliases:
            return {
                "auth_status": "unknown",
                "reason": f"evidence belongs to {payload.get('tool_name')}, not {tool_name}",
                "staleness": "unknown",
                "health_status_source": "unrelated_evidence",
            }
        raw_error = payload.get("raw_error") if isinstance(payload.get("raw_error"), dict) else {}
        failure_reason = str(payload.get("failure_reason") or "").lower()
        code = str(raw_error.get("code") or "").lower()
        status_code = raw_error.get("status")
        if code in AUTH_FAILURE_CODES or "token expired" in failure_reason or status_code in {401, 403}:
            return {
                "auth_status": "expired" if code == "token_expired" or status_code == 401 else "unhealthy",
                "reason": "last real_tool attempt failed due to connector authentication",
                "last_failure_code": code or "auth_failure",
                "last_failure_status": status_code,
                "staleness": "stale",
                "health_status_source": "previous_tool_failure",
            }
        if payload.get("status") == "success":
            return {
                "auth_status": "healthy",
                "reason": "last real_tool attempt succeeded",
                "staleness": "unknown",
                "health_status_source": "real_tool_attempt",
            }
        return {
            "auth_status": "unknown",
            "reason": "evidence does not prove connector auth health",
            "staleness": "unknown",
            "health_status_source": "previous_tool_failure",
        }

    def validate(self) -> dict[str, Any]:
        fixture = ConnectorAuthHealthGate.from_payload(
            {
                "tool_name": "github_search",
                "status": "failed",
                "raw_error": {"status": 401, "code": "token_expired"},
                "failure_reason": "token expired",
            }
        )
        github = fixture.check_tool("github_public_search", mode="real_tool")
        repo = fixture.check_tool("github_repo_read", mode="real_tool")
        request = fixture.check_tool("github_public_search", mode="real_tool_request")
        errors: list[str] = []
        if github["decision"] != "deny":
            errors.append("token_expired public search must deny real_tool execution")
        if repo["auth_status"] != "unknown":
            errors.append("github_public_search failure must not pollute github_repo_read")
        if request["decision"] != "allow":
            errors.append("real_tool_request must remain allowed because it does not execute network")
        return {"ok": not errors, "errors": errors}

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "ConnectorAuthHealthGate":
        return cls(evidence_payload=payload)


def generate_reports(
    *,
    run_dir: str | Path = "runs/connector-auth-health-001",
    evidence_path: str | Path = "runs/real-tool-approval-drill-001/tool_result.json",
    tool_name: str = "github_search",
) -> dict[str, Any]:
    target = Path(run_dir)
    target.mkdir(parents=True, exist_ok=True)
    evidence = Path(evidence_path)
    gate = ConnectorAuthHealthGate(evidence)
    health = gate.check_tool(tool_name, mode="real_tool")
    request_mode = gate.check_tool(tool_name, mode="real_tool_request")
    validation = gate.validate()
    payload = {
        "request_id": "connector-auth-health-001",
        "tool_name": tool_name,
        "health": health,
        "real_tool_request_gate": request_mode,
        "validation": validation,
        "real_tool_allowed_now": health["decision"] == "allow",
        "real_tool_blocked_reason": health["reason"] if health["decision"] != "allow" else "",
        "next_user_action": health["user_action"],
        "no_secret_read": True,
        "no_network_executed": True,
        "no_business_repo_modified": True,
        "created_at": utc_now(),
    }
    (target / "connector_auth_health_report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (target / "tool_credential_gate.json").write_text(
        json.dumps(health, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (target / "connector_auth_health_report.md").write_text(_render_report_md(payload), encoding="utf-8")
    (target / "tool_credential_gate.md").write_text(_render_gate_md(health), encoding="utf-8")
    audit = AuditLogger(target / "audit.jsonl")
    audit.record(
        request_id="connector-auth-health-001",
        event_type="connector_auth_health_checked",
        actor="orchestrator.connector_auth_health",
        payload={
            "tool_name": tool_name,
            "auth_status": health["auth_status"],
            "decision": health["decision"],
            "evidence_path": str(evidence),
            "network_executed": False,
        },
    )
    return payload


def _record(
    *,
    tool_name: str,
    source_id: str,
    connector_id: str,
    auth_status: ConnectorHealthStatus,
    decision: GateDecision,
    reason: str,
    mode: str,
    requires_user_action: bool,
    user_action: str,
    evidence_path: Path | None,
    auth_source: str = "",
    supports_repo_read: bool = False,
    supports_public_search: bool = False,
    last_failure_code: str | None = None,
    last_failure_status: int | str | None = None,
    staleness: str = "unknown",
    health_status_source: str = "unknown",
) -> dict[str, Any]:
    broad_status = "unhealthy" if auth_status in {"expired", "missing", "not_configured"} else auth_status
    can_generate_request = auth_status not in {"disabled", "not_configured"}
    return {
        "tool_name": tool_name,
        "source_id": source_id,
        "connector_id": connector_id,
        "auth_source": auth_source,
        "mode": mode,
        "status": broad_status,
        "auth_status": auth_status,
        "decision": decision,
        "reason": reason,
        "can_generate_real_tool_request": can_generate_request,
        "can_execute_real_tool": mode == "real_tool" and decision == "allow",
        "requires_user_action": requires_user_action,
        "user_action": user_action,
        "recommended_user_action": user_action,
        "supports_repo_read": supports_repo_read,
        "supports_public_search": supports_public_search,
        "staleness": staleness,
        "health_status_source": health_status_source,
        "last_failure_code": last_failure_code,
        "last_failure_status": last_failure_status,
        "evidence_path": str(evidence_path) if evidence_path else "",
        "checked_at": utc_now(),
    }


def _render_report_md(payload: dict[str, Any]) -> str:
    health = payload["health"]
    return (
        "# Connector Auth Health Report\n\n"
        f"- tool_name: {payload['tool_name']}\n"
        f"- connector_id: {health['connector_id']}\n"
        f"- auth_status: {health['auth_status']}\n"
        f"- decision: {health['decision']}\n"
        f"- real_tool_allowed_now: {payload['real_tool_allowed_now']}\n"
        f"- reason: {health['reason']}\n"
        f"- next_user_action: {payload['next_user_action']}\n"
        f"- no_secret_read: {payload['no_secret_read']}\n"
        f"- no_network_executed: {payload['no_network_executed']}\n"
        f"- no_business_repo_modified: {payload['no_business_repo_modified']}\n\n"
        "## Boundary\n\n"
        "- This gate checks known connector auth health before real_tool execution.\n"
        "- It does not read tokens, secrets, .env files, or private credentials.\n"
        "- real_tool_request remains allowed because it does not execute network calls.\n"
    )


def _render_gate_md(health: dict[str, Any]) -> str:
    return (
        "# Tool Credential Gate\n\n"
        f"- tool_name: {health['tool_name']}\n"
        f"- source_id: {health['source_id']}\n"
        f"- mode: {health['mode']}\n"
        f"- auth_status: {health['auth_status']}\n"
        f"- decision: {health['decision']}\n"
        f"- can_generate_real_tool_request: {health['can_generate_real_tool_request']}\n"
        f"- can_execute_real_tool: {health['can_execute_real_tool']}\n"
        f"- reason: {health['reason']}\n"
        f"- user_action: {health['user_action']}\n"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check connector auth health before real tool execution.")
    parser.add_argument("--evidence", default="runs/real-tool-approval-drill-001/tool_result.json")
    parser.add_argument("--run-dir", default="runs/connector-auth-health-001")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--tool", default="github_search")
    check.add_argument("--mode", default="real_tool", choices=["real_tool", "real_tool_request", "dry_run", "fixture"])
    run = sub.add_parser("run")
    run.add_argument("--tool", default="github_search")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    if args.command == "check":
        gate = ConnectorAuthHealthGate(Path(args.evidence))
        print(json.dumps(gate.check_tool(args.tool, mode=args.mode), ensure_ascii=False, indent=2))
        return
    if args.command == "run":
        print(
            json.dumps(
                generate_reports(run_dir=args.run_dir, evidence_path=args.evidence, tool_name=args.tool),
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.command == "validate":
        print(json.dumps(ConnectorAuthHealthGate().validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
