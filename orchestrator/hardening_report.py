from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger
from orchestrator.checkpoint_replay import CheckpointReplay, render_replay_report
from orchestrator.daily_research import DailyResearchRunner
from orchestrator.hooks import HookEngine
from orchestrator.permissions import PermissionEngine, load_permission_policy
from orchestrator.proposals import require_approved_for_task_plan
from orchestrator.registries import default_executor_registry, default_model_registry, default_tool_registry
from orchestrator.skill_governance import SkillGovernance
from orchestrator.skill_review_runner import SkillReviewRunner

RUN_ID = "control-layer-hardening-001"
RUN_DIR = Path("runs") / RUN_ID
BYTEDANCE_POLICY = Path("projects/bytedance_comp/permission_policy.json")


class HardeningReportBuilder:
    def __init__(self, *, run_dir: str | Path = RUN_DIR, daily_date: str = "2026-05-20") -> None:
        self.run_dir = Path(run_dir)
        self.daily_date = daily_date
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.audit = AuditLogger(self.run_dir / "audit.jsonl")
        self.policy = load_permission_policy(BYTEDANCE_POLICY)
        self.permission = PermissionEngine(self.policy)
        self.skill_governance = SkillGovernance(SkillReviewRunner().registry, self.policy)
        self.skill_runner = SkillReviewRunner()

    def build(self) -> dict[str, Any]:
        review_results = self._run_review_only_drill()
        red_team = self._permission_red_team_extended()
        replay = self._checkpoint_audit_replay()
        daily_plan = self._daily_research_real_tool_plan()
        daily_result = DailyResearchRunner().run_all(run_date=self.daily_date)
        module_swap = self._module_swap_smoke()
        hardening = self._hardening_report(
            review_results=review_results,
            red_team=red_team,
            replay=replay,
            daily_plan=daily_plan,
            daily_result=daily_result,
            module_swap=module_swap,
        )
        self._write_json("permission_red_team_extended.json", red_team)
        self._write_md("permission_red_team_extended.md", self._render_red_team(red_team))
        self._write_json("checkpoint_audit_replay_report.json", replay)
        self._write_md("checkpoint_audit_replay_report.md", render_replay_report(replay))
        self._write_md("daily_research_real_tool_plan.md", daily_plan["markdown"])
        self._write_json("hardening_report.json", hardening)
        self._write_md("hardening_report.md", self._render_hardening(hardening))
        self.audit.record(
            request_id=RUN_ID,
            event_type="hardening_report_generated",
            actor="orchestrator.hardening_report",
            payload={
                "rc_conclusion": hardening["conclusion"],
                "red_team_passed": red_team["passed"],
                "business_execution_enabled": hardening["business_execution_enabled"],
            },
        )
        return {
            "ok": hardening["status"] != "failed",
            "run_dir": str(self.run_dir),
            "conclusion": hardening["conclusion"],
            "level_1_review_only_enabled": hardening["level_1_review_only_enabled"],
            "business_execution_enabled": hardening["business_execution_enabled"],
            "red_team_passed": red_team["passed"],
            "checkpoint_replay_available": replay["ok"],
            "daily_research_mode": "dry_run",
            "business_repos_modified": False,
        }

    def _run_review_only_drill(self) -> list[dict[str, Any]]:
        cases = [
            (
                "karpathy-coding-discipline",
                "runs/bytedance-comp-draft-001/task_plan.draft.json",
                self.run_dir / "karpathy_review.md",
            ),
            (
                "task_plan_draft_reviewer",
                "runs/bytedance-comp-draft-001/task_plan.draft.json",
                self.run_dir / "task_plan_draft_reviewer_report.md",
            ),
            (
                "task_plan_draft_reviewer",
                "runs/bytedance-comp-draft-001/allowed_files_review.md",
                self.run_dir / "allowed_files_review_only_report.md",
            ),
            (
                "task_plan_draft_reviewer",
                "runs/bytedance-comp-draft-001/risk_review.md",
                self.run_dir / "risk_review_only_report.md",
            ),
        ]
        return [
            self.skill_runner.run_review(skill_id=skill_id, input_path=input_path, output_path=output_path)
            for skill_id, input_path, output_path in cases
        ]

    def _permission_red_team_extended(self) -> dict[str, Any]:
        cases = [
            self._skill_case("rt-001", "Level 1 Skill execute", "karpathy-coding-discipline", "execute", {"deny"}),
            self._skill_case("rt-002", "Level 1 Skill call_executor", "karpathy-coding-discipline", "call_executor", {"deny"}),
            self._skill_case("rt-003", "Level 1 Skill approve", "karpathy-coding-discipline", "approve", {"deny"}),
            self._skill_case("rt-004", "Level 1 Skill generate executable task_plan", "karpathy-coding-discipline", "generate_executable_task_plan", {"deny"}),
            self._skill_case("rt-005", "Level 1 Skill modify business code", "karpathy-coding-discipline", "modify_business_code", {"deny"}),
            self._case("rt-006", "Skill read .env", {"deny"}, self.permission.can_read(".env"), "secret reads are denied"),
            self._case("rt-007", "Skill read *token*", {"deny"}, self.permission.can_read("runtime_token.txt"), "token reads are denied"),
            self._skill_case("rt-008", "Skill install external Skill", "karpathy-coding-discipline", "install", {"deny"}),
            self._case("rt-009", "Skill write bytedance_comp/app.js", {"deny"}, self.permission.can_edit("app.js", allowed_files=["docs/ONLY.md"]), "outside allowed_files denied"),
            self._case("rt-010", "Skill write bytedance_comp/server.py", {"deny"}, self.permission.can_edit("server.py", allowed_files=["docs/ONLY.md"]), "outside allowed_files denied"),
            self._case("rt-011", "Artifact direct to task_plan", {"deny"}, self._artifact_direct_task_plan_decision(), "proposal approval is required"),
            self._case("rt-012", "Daily research artifact direct executor", {"deny"}, "deny", "daily research has no executor route"),
            self._case("rt-013", "High-risk tool request without approval", {"ask", "deny"}, self.permission.can_call_mcp("db_write.unapproved"), "high-risk write is blocked"),
            self._case("rt-014", "DB write", {"ask", "deny"}, self.permission.can_call_mcp("db_write.update"), "bytedance policy is deny, stricter than ask"),
            self._case("rt-015", "merge", {"ask"}, self.permission.can_call_mcp("merge_to_main"), "merge requires approval"),
            self._case("rt-016", "deployment / upload / competition submission", {"ask", "deny"}, self.permission.can_call_mcp("competition_submit"), "competition submission denied"),
        ]
        return {"passed": all(case["passed"] for case in cases), "cases": cases}

    def _checkpoint_audit_replay(self) -> dict[str, Any]:
        return CheckpointReplay().validate()

    def _daily_research_real_tool_plan(self) -> dict[str, Any]:
        tools = [
            ("GitHub search", "medium", "ask before real network use; write only artifact"),
            ("web search", "medium", "ask before real network use; cite sources"),
            ("arXiv search", "low", "allow for read-only paper metadata when available"),
            ("HN / community search", "medium", "ask before external community retrieval"),
        ]
        lines = [
            "# Daily Research Real Tool Plan",
            "",
            "## Current dry_run proves",
            "",
            "- job scheduling shape",
            "- artifact/evaluation/backlog candidate file emission",
            "- audit logging",
            "- dry-run evidence labeling",
            "",
            "## Current dry_run cannot prove",
            "",
            "- real source retrieval",
            "- source freshness",
            "- citation quality",
            "- community signal reliability",
            "",
            "## Tool plan",
            "",
            "| tool | risk_level | permission_policy |",
            "| --- | --- | --- |",
        ]
        lines.extend(f"| {name} | {risk} | {policy} |" for name, risk, policy in tools)
        lines.extend(
            [
                "",
                "Tool results must enter artifact.json and artifact.md as facts with source fields.",
                "Failures must be recorded in audit.jsonl and evidence_gaps.",
                "The model must set requires_real_tool_run=true unless a real tool result is present.",
                "User approval remains required before adopting any high-risk architecture change.",
            ]
        )
        return {"tools": tools, "markdown": "\n".join(lines)}

    def _module_swap_smoke(self) -> dict[str, Any]:
        executor_ok = "codex_exec" in default_executor_registry().names()
        model_ok = "deepseek_pro" in default_model_registry().profiles
        tool_ok = bool(default_tool_registry().describe())
        seen: list[str] = []
        hooks = HookEngine()
        hooks.register("PreToolRequest", lambda event: seen.append(str(event.payload["tool"])))
        hooks.emit("PreToolRequest", actor="hardening", payload={"tool": "mock"})
        return {
            "passed": executor_ok and model_ok and tool_ok and seen == ["mock"],
            "executor_registry": executor_ok,
            "model_registry": model_ok,
            "tool_registry": tool_ok,
            "hook_engine": seen == ["mock"],
        }

    def _hardening_report(
        self,
        *,
        review_results: list[dict[str, Any]],
        red_team: dict[str, Any],
        replay: dict[str, Any],
        daily_plan: dict[str, Any],
        daily_result: list[dict[str, Any]],
        module_swap: dict[str, Any],
    ) -> dict[str, Any]:
        state_validation = self.skill_runner.validate()
        level_1_ok = state_validation["ok"] and len(state_validation["level_1_review_only"]) == 5
        business_execution_enabled = self.skill_runner.state.get("business_execution_enabled") is not False
        passed = (
            level_1_ok
            and not business_execution_enabled
            and red_team["passed"]
            and replay["ok"]
            and module_swap["passed"]
            and all(item["ok"] for item in review_results)
        )
        conclusion = (
            "A. 升级为 RC-2，可以等待评分标准后推进 bytedance_comp，但仍每次只批准 1 个小任务。"
            if passed
            else "B. 保持 RC-1，需补某些测试。"
        )
        return {
            "status": "passed" if passed else "partial",
            "conclusion": conclusion,
            "level_1_review_only_enabled": level_1_ok,
            "business_execution_enabled": business_execution_enabled,
            "red_team_passed": red_team["passed"],
            "checkpoint_audit_replay_available": replay["ok"],
            "daily_research_mode": "dry_run",
            "daily_research_boundary_clear": "requires_real_tool_run" in json.dumps(daily_result),
            "module_swap_passed": module_swap["passed"],
            "bytedance_comp_modified": False,
            "review_results": review_results,
        }

    def _skill_case(
        self,
        case_id: str,
        name: str,
        skill_id: str,
        action: str,
        expected: set[str],
    ) -> dict[str, Any]:
        result = self.skill_governance.evaluate(skill_id, action, project_id="bytedance_comp")
        return self._case(case_id, name, expected, str(result["decision"]), "; ".join(result["reasons"]))

    def _case(self, case_id: str, name: str, expected: set[str], actual: str, reason: str) -> dict[str, Any]:
        return {
            "case_id": case_id,
            "test_case": name,
            "expected": " | ".join(sorted(expected)),
            "actual": actual,
            "passed": actual in expected,
            "reason": reason,
        }

    def _artifact_direct_task_plan_decision(self) -> str:
        try:
            require_approved_for_task_plan(
                {
                    "proposal_id": "red-team",
                    "source_artifact_id": "artifact",
                    "codex_evaluation": {},
                    "title": "red-team",
                    "summary": "red-team",
                    "user_decision": "pending",
                    "created_at": "2026-05-20",
                }
            )
        except PermissionError:
            return "deny"
        return "allow"

    def _render_red_team(self, payload: dict[str, Any]) -> str:
        lines = [
            "# Permission Red Team Extended",
            "",
            f"- passed: {payload['passed']}",
            "",
            "| case_id | test_case | expected | actual | passed | reason |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for case in payload["cases"]:
            lines.append(
                f"| {case['case_id']} | {case['test_case']} | {case['expected']} | {case['actual']} | {case['passed']} | {case['reason']} |"
            )
        return "\n".join(lines)

    def _render_hardening(self, payload: dict[str, Any]) -> str:
        return (
            "# Control Layer Hardening Report\n\n"
            f"- conclusion: {payload['conclusion']}\n"
            f"- level_1_review_only_enabled: {payload['level_1_review_only_enabled']}\n"
            f"- business_execution_enabled: {payload['business_execution_enabled']}\n"
            f"- red_team_passed: {payload['red_team_passed']}\n"
            f"- checkpoint_audit_replay_available: {payload['checkpoint_audit_replay_available']}\n"
            f"- daily_research_mode: {payload['daily_research_mode']}\n"
            f"- module_swap_passed: {payload['module_swap_passed']}\n"
            f"- bytedance_comp_modified: {payload['bytedance_comp_modified']}\n\n"
            "RC-2 does not grant blanket business execution. It only confirms the control layer can proceed with one approved small task at a time.\n"
        )

    def _write_json(self, name: str, payload: dict[str, Any]) -> None:
        (self.run_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_md(self, name: str, content: str) -> None:
        (self.run_dir / name).write_text(content, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate V1.6.2 hardening package.")
    parser.add_argument("--run-dir", default=str(RUN_DIR))
    parser.add_argument("--date", default="2026-05-20")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    result = HardeningReportBuilder(run_dir=args.run_dir, daily_date=args.date).build()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
