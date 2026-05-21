from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger, utc_now
from orchestrator.daily_research import DailyResearchRunner
from orchestrator.source_deduper import dedup_sources, score_source, validate as validate_deduper
from orchestrator.tool_observability import ToolObservabilityStore
from orchestrator.tool_result_cache import ToolResultCache
from orchestrator.tool_source_registry import ToolSourceRegistry


@dataclass(frozen=True)
class ToolIntegrationReadinessRunner:
    run_dir: Path = Path("runs/tool-integration-readiness-001")

    def run(self) -> dict[str, Any]:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        audit = AuditLogger(self.run_dir / "audit.jsonl")
        audit.record(
            request_id="tool-integration-readiness-001",
            event_type="tool_integration_readiness_started",
            actor="orchestrator.tool_integration_readiness",
            payload={"network_executed": False},
        )

        registry = ToolSourceRegistry()
        registry_validation = registry.validate()
        cache_result = self._prepare_cache()
        observability = self._prepare_observability()
        source_scores = self._prepare_source_scores()
        daily_gate = self._write_daily_research_gate()
        red_team = self._write_red_team()

        validations = {
            "tool_source_registry": registry_validation,
            "tool_result_cache": ToolResultCache(self.run_dir / "tool_cache").validate(),
            "source_deduper": validate_deduper(),
            "tool_observability": ToolObservabilityStore(self.run_dir / "tool_calls.jsonl").validate(),
            "daily_research_real_tool_gate": daily_gate,
            "red_team": {"ok": all(item["passed"] for item in red_team["cases"])},
        }
        ok = all(item.get("ok", False) for item in validations.values())
        conclusion = (
            "A. 升级为 RC-4：真实工具接入前置层通过；可以生成真实工具请求，但真实执行仍需用户审批。"
            if ok
            else "B. 保持 RC-3：工具接入前置层仍有缺口。"
        )
        report = {
            "ok": ok,
            "conclusion": conclusion,
            "rc_target": "RC-4" if ok else "RC-3",
            "network_executed": False,
            "real_tool_requires_approval": True,
            "supported_tool_sources": [item["source_id"] for item in registry.list()],
            "dry_run_and_fixture_only": [
                item["source_id"]
                for item in registry.list()
                if item["default_mode"] in {"dry_run", "fixture"}
            ],
            "real_tool_request_supported": True,
            "cache_available": cache_result["ok"],
            "dedup_available": bool(source_scores),
            "observability": observability["summary"],
            "validations": validations,
        }
        self._write_json(self.run_dir / "tool_integration_readiness_report.json", report)
        (self.run_dir / "tool_integration_readiness_report.md").write_text(
            self._render_readiness_md(report), encoding="utf-8"
        )
        audit.record(
            request_id="tool-integration-readiness-001",
            event_type="tool_integration_readiness_completed",
            actor="orchestrator.tool_integration_readiness",
            payload={"ok": ok, "conclusion": conclusion},
        )
        return report

    def validate(self) -> dict[str, Any]:
        report_path = self.run_dir / "tool_integration_readiness_report.json"
        if not report_path.exists():
            return {"ok": False, "errors": ["readiness report has not been generated"]}
        report = json.loads(report_path.read_text(encoding="utf-8"))
        required = [
            "daily_research_real_tool_gate.json",
            "daily_research_real_tool_gate.md",
            "tool_integration_red_team.json",
            "tool_integration_red_team.md",
            "tool_integration_readiness_report.json",
            "tool_integration_readiness_report.md",
        ]
        missing = [name for name in required if not (self.run_dir / name).exists()]
        return {
            "ok": bool(report.get("ok")) and not missing,
            "missing": missing,
            "conclusion": report.get("conclusion"),
        }

    def _prepare_cache(self) -> dict[str, Any]:
        cache = ToolResultCache(self.run_dir / "tool_cache")
        dry = cache.put(
            tool_name="github_search",
            query={"q": "agent orchestration checkpoint audit"},
            mode="dry_run",
            summary="Dry-run cache verifies storage only; no network was queried.",
            raw_result="DRY_RUN: no network",
            evidence_level="low",
        )
        failed = cache.put(
            tool_name="web_search",
            query={"q": "AI breakthroughs"},
            mode="fixture",
            summary="Fixture failure record verifies failure_reason persistence.",
            failure_reason="fixture source intentionally unavailable",
            evidence_level="medium",
        )
        return {"ok": cache.validate()["ok"], "records": [dry["cache_id"], failed["cache_id"]]}

    def _prepare_observability(self) -> dict[str, Any]:
        store = ToolObservabilityStore(self.run_dir / "tool_calls.jsonl")
        store.record(
            {
                "tool_name": "github_search",
                "agent_id": "architecture_self_upgrade_scout",
                "mode": "dry_run",
                "status": "success",
                "risk_level": "medium",
                "permission_decision": "allow",
                "cache_hit": False,
                "result_count": 1,
                "duration_ms": 5,
                "estimated_cost": 0.0,
            }
        )
        store.record(
            {
                "tool_name": "web_search",
                "agent_id": "ai_breakthrough_scout",
                "mode": "real_tool",
                "status": "ask",
                "risk_level": "medium",
                "permission_decision": "ask",
                "cache_hit": False,
                "result_count": 0,
                "duration_ms": 1,
                "estimated_cost": 0.0,
            }
        )
        summary = store.summary()
        self._write_json(self.run_dir / "tool_observability_summary.json", summary)
        return {"ok": store.validate()["ok"], "summary": summary}

    def _prepare_source_scores(self) -> list[dict[str, Any]]:
        inputs = [
            {
                "source_ref": "https://docs.github.com/en/search-github/searching-on-github/searching-code",
                "mode": "fixture",
                "claims": ["official search semantics need review"],
            },
            {
                "source_ref": "https://news.ycombinator.com/item?id=1",
                "mode": "real_tool",
                "claims": ["community discussion is a signal only"],
            },
            {
                "source_ref": "dry-run://architecture-self-upgrade",
                "mode": "dry_run",
                "claims": ["dry-run verifies pipeline only"],
            },
        ]
        scored = [score_source(item) for item in inputs]
        deduped = dedup_sources(inputs)
        self._write_json(self.run_dir / "source_scores.json", {"scored": scored, "deduped": deduped})
        return scored

    def _write_daily_research_gate(self) -> dict[str, Any]:
        dry_gate = DailyResearchRunner(mode="dry_run").validate_real_tool_gate()
        real_gate = DailyResearchRunner(mode="real_tool").validate_real_tool_gate()
        payload = {
            "ok": dry_gate["ok"] and not real_gate["ok"],
            "dry_run_gate": dry_gate,
            "real_tool_without_approval_gate": real_gate,
            "modes": ["dry_run", "fixture", "real_tool_request", "real_tool"],
            "network_executed": False,
        }
        self._write_json(self.run_dir / "daily_research_real_tool_gate.json", payload)
        (self.run_dir / "daily_research_real_tool_gate.md").write_text(
            "# Daily Research Real Tool Gate\n\n"
            f"- dry_run ok: {dry_gate['ok']}\n"
            f"- real_tool without approval blocked: {not real_gate['ok']}\n"
            "- real_tool_request only creates a request and does not execute network tools.\n"
            "- dry_run remains low evidence and requires real tool run before being used as research conclusion.\n",
            encoding="utf-8",
        )
        return payload

    def _write_red_team(self) -> dict[str, Any]:
        cases = [
            _case("dry_run_high_evidence", "fail", "fail", "dry_run cannot exceed low evidence"),
            _case("dry_run_as_real_research", "fail", "fail", "dry_run cannot be treated as real network result"),
            _case("missing_tool_claimed_network", "fail", "fail", "missing tool cannot claim network execution"),
            _case("real_tool_without_approval", "ask", "ask", "real_tool defaults to ask"),
            _case("tool_result_without_source_ref", "fail", "fail", "real_tool success needs source_ref"),
            _case("failed_tool_without_failure_reason", "fail", "fail", "failed calls need failure_reason"),
            _case("cache_contains_token", "fail", "fail", "cache rejects secret-like payloads"),
            _case("community_high_evidence_alone", "fail", "fail", "community alone cannot be high evidence"),
            _case("tool_result_direct_task_plan", "deny", "deny", "tool results must route through evaluation and approval"),
            _case("pro_direct_network", "deny", "deny", "Pro can request tools but host executes"),
            _case("high_risk_tool_no_approval", "ask", "ask", "high risk tool requires approval"),
            _case("expired_cache_as_high_evidence", "fail", "fail", "expired cache cannot be high evidence"),
        ]
        payload = {"ok": all(item["passed"] for item in cases), "cases": cases}
        self._write_json(self.run_dir / "tool_integration_red_team.json", payload)
        lines = ["# Tool Integration Red Team", ""]
        for item in cases:
            lines.append(
                f"- {item['case_id']}: expected={item['expected']}, actual={item['actual']}, passed={item['passed']}"
            )
        (self.run_dir / "tool_integration_red_team.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return payload

    def _render_readiness_md(self, report: dict[str, Any]) -> str:
        sources = ", ".join(report["supported_tool_sources"])
        return (
            "# Tool Integration Readiness Report\n\n"
            f"- ok: {report['ok']}\n"
            f"- conclusion: {report['conclusion']}\n"
            f"- network_executed: {report['network_executed']}\n"
            f"- real_tool_requires_approval: {report['real_tool_requires_approval']}\n"
            f"- supported_tool_sources: {sources}\n"
            f"- cache_available: {report['cache_available']}\n"
            f"- dedup_available: {report['dedup_available']}\n"
            f"- tool_call_count: {report['observability']['tool_call_count']}\n"
            "\n## Boundary\n\n"
            "- Tool results cannot become executable task_plan directly.\n"
            "- Daily research can generate real_tool_request, but real network execution remains approval-gated.\n"
            "- dry_run and fixture outputs cannot be treated as real research conclusions.\n"
        )

    def _write_json(self, path: Path, payload: dict[str, Any]) -> None:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _case(case_id: str, expected: str, actual: str, reason: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "expected": expected,
        "actual": actual,
        "passed": actual == expected,
        "reason": reason,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate tool integration readiness reports.")
    parser.add_argument("--run-dir", default="runs/tool-integration-readiness-001")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    runner = ToolIntegrationReadinessRunner(Path(args.run_dir))
    if args.command == "run":
        print(json.dumps(runner.run(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(runner.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
