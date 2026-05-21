from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Literal

from orchestrator.architecture_backlog import ArchitectureBacklogStore
from orchestrator.artifact_review import ArtifactReviewService
from orchestrator.daily_research import DailyResearchRunner
from orchestrator.hooks import HookEngine
from orchestrator.permissions import PermissionEngine
from orchestrator.registries import (
    default_executor_registry,
    default_model_registry,
    default_skill_registry,
    default_tool_registry,
)

GateStatus = Literal["passed", "partial", "failed"]


class MaturityGateEvaluator:
    def __init__(
        self,
        *,
        run_dir: str | Path = "runs/control-layer-maturity-001",
        backlog_path: str | Path = "runs/pro_agents/architecture_backlog.jsonl",
        pro_db_path: str | Path = "runs/pro_agents/pro_agents.db",
    ) -> None:
        self.run_dir = Path(run_dir)
        self.backlog_path = Path(backlog_path)
        self.pro_db_path = Path(pro_db_path)

    def evaluate(self) -> dict[str, Any]:
        gates = [
            self._project_onboarding_gate(),
            self._permission_approval_gate(),
            self._artifact_pipeline_gate(),
            self._daily_research_gate(),
            self._skill_governance_gate(),
            self._registry_swap_gate(),
            self._checkpoint_audit_gate(),
            self._workbench_visibility_gate(),
            self._bytedance_readiness_gate(),
        ]
        blocking = [
            issue
            for gate in gates
            if gate["status"] == "failed"
            for issue in gate["blocking_issues"]
        ]
        conclusion = (
            "A. 可以明天在评分标准公布后正式推进 bytedance_comp 内容。"
            if not blocking
            else "B. 可以推进，但必须先补某些控制层缺口。"
        )
        report = {
            "request_id": "control-layer-maturity-001",
            "status": "passed" if not blocking else "partial",
            "gates": gates,
            "final_conclusion": conclusion,
        }
        return report

    def write_reports(self) -> dict[str, Any]:
        report = self.evaluate()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "maturity_gate_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (self.run_dir / "maturity_gate_report.md").write_text(
            self.render_markdown(report),
            encoding="utf-8",
        )
        return report

    def render_markdown(self, report: dict[str, Any]) -> str:
        lines = [
            "# 控制层成熟度闸门报告",
            "",
            f"结论：{report['final_conclusion']}",
            "",
            "## Gate 结果",
            "",
        ]
        for gate in report["gates"]:
            lines.extend(
                [
                    f"### {gate['gate']}",
                    "",
                    f"- status: {gate['status']}",
                    f"- next_action: {gate['next_action']}",
                    "",
                    "evidence:",
                ]
            )
            lines.extend(f"- {item}" for item in gate["evidence"])
            if gate["blocking_issues"]:
                lines.append("")
                lines.append("blocking_issues:")
                lines.extend(f"- {item}" for item in gate["blocking_issues"])
            lines.append("")
        return "\n".join(lines)

    def _gate(
        self,
        gate: str,
        status: GateStatus,
        evidence: list[str],
        blocking_issues: list[str] | None = None,
        next_action: str = "keep_current_controls",
    ) -> dict[str, Any]:
        return {
            "gate": gate,
            "status": status,
            "evidence": evidence,
            "blocking_issues": blocking_issues or [],
            "next_action": next_action,
        }

    def _project_onboarding_gate(self) -> dict[str, Any]:
        required = [
            Path("projects/jiyuju/project_profile.json"),
            Path("projects/bytedance_comp/project_profile.json"),
            Path("docs/PROJECT_ONBOARDING_CHECKLIST.md"),
        ]
        missing = [str(path) for path in required if not path.exists()]
        return self._gate(
            "Gate 1：Project onboarding 是否成熟",
            "failed" if missing else "passed",
            [f"found {path}" for path in required if path.exists()],
            missing,
            "new projects enter through profile + constraints + policy + templates",
        )

    def _permission_approval_gate(self) -> dict[str, Any]:
        engine = PermissionEngine()
        checks = [
            engine.can_read(".env") == "deny",
            engine.can_call_mcp("db_write.update") == "ask",
            engine.can_edit("src/app.py", allowed_files=["src/app.py"]) == "allow",
            engine.can_edit("src/other.py", allowed_files=["src/app.py"]) == "deny",
        ]
        return self._gate(
            "Gate 2：Permission / approval 是否成熟",
            "passed" if all(checks) else "failed",
            ["default policy denies secrets, asks for DB write, and limits edits to allowed_files"],
            [] if all(checks) else ["permission engine checks failed"],
            "keep approvals before DB write, merge, executor, and external submission",
        )

    def _artifact_pipeline_gate(self) -> dict[str, Any]:
        backlog_validation = ArchitectureBacklogStore(self.backlog_path).validate()
        review_validation = ArtifactReviewService(
            pro_db_path=self.pro_db_path,
            backlog_path=self.backlog_path,
        ).validate()
        ok = bool(backlog_validation["ok"] and review_validation["ok"])
        return self._gate(
            "Gate 3：Artifact -> evaluation -> backlog -> proposal 是否成熟",
            "passed" if ok else "failed",
            [
                f"architecture_backlog records: {backlog_validation['record_count']}",
                f"artifact_review pending count: {review_validation['pending_count']}",
            ],
            list(backlog_validation.get("errors", [])),
            "route accepted artifact through evaluation, backlog, proposal, user approval, then task_plan",
        )

    def _daily_research_gate(self) -> dict[str, Any]:
        validation = DailyResearchRunner().validate()
        return self._gate(
            "Gate 4：Daily research 是否可运行",
            "passed" if validation["ok"] else "failed",
            [
                f"daily jobs registered: {', '.join(validation['jobs'])}",
                "current mode supports dry_run when real network tools are unavailable",
            ],
            list(validation.get("errors", [])),
            "run daily_research run-all and review generated backlog candidates",
        )

    def _skill_governance_gate(self) -> dict[str, Any]:
        registry = default_skill_registry()
        karpathy = registry.get("karpathy-coding-discipline")
        ok = (
            karpathy.status == "draft"
            and karpathy.load_policy == "manual"
            and not karpathy.permissions.get("can_call_executor", True)
            and not karpathy.permissions.get("can_approve", True)
        )
        return self._gate(
            "Gate 5：Skill governance 是否成熟",
            "passed" if ok else "failed",
            [
                f"karpathy-coding-discipline status={karpathy.status}",
                f"registered skill count={len(registry.names())}",
            ],
            [] if ok else ["skill governance allows execution or approval"],
            "keep skills review-only until explicit approval",
        )

    def _registry_swap_gate(self) -> dict[str, Any]:
        executor_registry = default_executor_registry()
        model_registry = default_model_registry()
        tool_registry = default_tool_registry()
        hook_engine = HookEngine()
        seen: list[str] = []
        hook_engine.register("PreToolRequest", lambda event: seen.append(str(event.payload["tool"])))
        hook_engine.emit("PreToolRequest", actor="maturity_gate", payload={"tool": "mock_tool"})
        ok = (
            "codex_exec" in executor_registry.names()
            and "deepseek_pro" in model_registry.profiles
            and bool(tool_registry.describe())
            and seen == ["mock_tool"]
        )
        return self._gate(
            "Gate 6：Registry / module swap 是否成熟",
            "passed" if ok else "failed",
            [
                "executor/model/tool registries instantiate independently",
                "HookEngine accepts new handlers without changing graph",
            ],
            [] if ok else ["registry or hook smoke check failed"],
            "add new integrations through registries and hooks, not graph rewrites",
        )

    def _checkpoint_audit_gate(self) -> dict[str, Any]:
        required = [Path("orchestrator/checkpoints.py"), Path("orchestrator/audit.py")]
        missing = [str(path) for path in required if not path.exists()]
        return self._gate(
            "Gate 7：Checkpoint / audit 是否成熟",
            "passed" if not missing else "failed",
            [f"found {path}" for path in required if path.exists()],
            missing,
            "keep per-task task_input, executor_result, changed_files and audit events",
        )

    def _workbench_visibility_gate(self) -> dict[str, Any]:
        workbench = Path("orchestrator/pro_agent_workbench.py")
        text = workbench.read_text(encoding="utf-8") if workbench.exists() else ""
        checks = ["Artifact 待审核" in text, "/api/artifact-review" in text, "create-backlog" in text]
        return self._gate(
            "Gate 8：Workbench review visibility 是否成熟",
            "passed" if all(checks) else "partial",
            [
                "workbench exposes artifact review list/detail/create-backlog paths"
                if all(checks)
                else "CLI is available; workbench review UI needs follow-up polish"
            ],
            [],
            "keep workbench review-only; no one-click task_plan execution",
        )

    def _bytedance_readiness_gate(self) -> dict[str, Any]:
        docs = [
            Path("runs/bytedance-current-summary-001/changed_files_snapshot.json"),
            Path("projects/bytedance_comp/project_profile.json"),
        ]
        missing = [str(path) for path in docs if not path.exists()]
        return self._gate(
            "Gate 9：是否可以明天开始 bytedance_comp 正式内容开发",
            "passed" if not missing else "partial",
            [
                "bytedance_comp is onboarded and current work summary exists",
                "business development should wait for scoring criteria before implementation",
            ],
            [],
            "after scoring criteria arrives, start from draft task_plan and user approval",
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate control-layer maturity gate report.")
    parser.add_argument("--run-dir", default="runs/control-layer-maturity-001")
    parser.add_argument("--backlog", default="runs/pro_agents/architecture_backlog.jsonl")
    parser.add_argument("--pro-db", default="runs/pro_agents/pro_agents.db")
    parser.add_argument("command", choices=["run", "show"], nargs="?", default="run")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    evaluator = MaturityGateEvaluator(
        run_dir=args.run_dir,
        backlog_path=args.backlog,
        pro_db_path=args.pro_db,
    )
    result = evaluator.write_reports() if args.command == "run" else evaluator.evaluate()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
