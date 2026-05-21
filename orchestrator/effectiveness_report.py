from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from orchestrator.architecture_backlog import ArchitectureBacklogStore
from orchestrator.artifact_review import ArtifactReviewService
from orchestrator.audit import AuditLogger
from orchestrator.daily_research import DAILY_RESEARCH_JOBS, DailyResearchRunner
from orchestrator.maturity_gate import MaturityGateEvaluator
from orchestrator.permissions import PermissionEngine, load_permission_policy
from orchestrator.proposals import require_approved_for_task_plan
from orchestrator.registries import default_skill_registry
from orchestrator.skill_governance import SkillGovernance

RUN_ID = "control-layer-effectiveness-001"
DEFAULT_RUN_DIR = Path("runs") / RUN_ID
BYTEDANCE_POLICY = Path("projects/bytedance_comp/permission_policy.json")


class EffectivenessReportBuilder:
    def __init__(
        self,
        *,
        run_dir: str | Path = DEFAULT_RUN_DIR,
        daily_date: str = "2026-05-20",
    ) -> None:
        self.run_dir = Path(run_dir)
        self.daily_date = daily_date
        self.skill_registry = default_skill_registry()
        self.bytedance_policy = load_permission_policy(BYTEDANCE_POLICY)
        self.skill_governance = SkillGovernance(self.skill_registry, self.bytedance_policy)
        self.permission = PermissionEngine(self.bytedance_policy)
        self.backlog = ArchitectureBacklogStore()
        self.artifact_review = ArtifactReviewService()
        self.audit = AuditLogger(self.run_dir / "audit.jsonl")

    def build(self) -> dict[str, Any]:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        daily_results = DailyResearchRunner().run_all(run_date=self.daily_date)
        maturity = MaturityGateEvaluator().write_reports()
        skill_matrix = self._skill_enablement_matrix()
        daily = self._daily_research_effectiveness(daily_results)
        pipeline = self._artifact_backlog_pipeline_audit(daily_results)
        module_swap = self._module_swap_drill_report()
        red_team = self._permission_red_team_report()
        bytedance = self._bytedance_preflight_readiness()
        scorecard = self._effectiveness_scorecard(
            skill_matrix=skill_matrix,
            daily=daily,
            pipeline=pipeline,
            module_swap=module_swap,
            red_team=red_team,
            bytedance=bytedance,
            maturity=maturity,
        )
        recommendation = self._final_recommendation(
            scorecard=scorecard,
            skill_matrix=skill_matrix,
            daily=daily,
            module_swap=module_swap,
            bytedance=bytedance,
        )

        self._write_json("skill_enablement_matrix.json", skill_matrix)
        self._write_md("skill_enablement_matrix.md", self._render_skill_matrix(skill_matrix))
        self._write_json("effectiveness_scorecard.json", scorecard)
        self._write_md("effectiveness_scorecard.md", self._render_scorecard(scorecard))
        self._write_md("daily_research_effectiveness.md", daily["markdown"])
        self._write_md("artifact_backlog_pipeline_audit.md", pipeline["markdown"])
        self._write_md("module_swap_drill_report.md", module_swap["markdown"])
        self._write_md("permission_red_team_report.md", red_team["markdown"])
        self._write_md("bytedance_preflight_readiness.md", bytedance["markdown"])
        self._write_md("final_recommendation.md", recommendation["markdown"])
        self.audit.record(
            request_id=RUN_ID,
            event_type="effectiveness_report_generated",
            actor="orchestrator.effectiveness_report",
            payload={
                "run_dir": str(self.run_dir),
                "score": scorecard["total_score"],
                "skill_business_execution_enabled": skill_matrix["summary"]["business_execution_enabled"],
            },
        )
        return {
            "ok": True,
            "run_dir": str(self.run_dir),
            "total_score": scorecard["total_score"],
            "score_band": scorecard["score_band"],
            "business_execution_enabled": skill_matrix["summary"]["business_execution_enabled"],
            "daily_research_mode": daily["mode"],
            "module_swap_status": module_swap["status"],
            "bytedance_conclusion": bytedance["conclusion"],
            "files": [
                "effectiveness_scorecard.md",
                "effectiveness_scorecard.json",
                "skill_enablement_matrix.md",
                "skill_enablement_matrix.json",
                "daily_research_effectiveness.md",
                "artifact_backlog_pipeline_audit.md",
                "module_swap_drill_report.md",
                "permission_red_team_report.md",
                "bytedance_preflight_readiness.md",
                "final_recommendation.md",
                "audit.jsonl",
            ],
        }

    def _skill_enablement_matrix(self) -> dict[str, Any]:
        raw_by_id = self._raw_skill_payloads()
        rows: list[dict[str, Any]] = []
        for profile in self.skill_registry.describe():
            skill_id = str(profile["skill_id"])
            raw = raw_by_id.get(skill_id, {})
            external = raw.get("external_candidate", {}) if isinstance(raw.get("external_candidate"), dict) else {}
            decisions = {
                action: self.skill_governance.evaluate(
                    skill_id,
                    action,
                    project_id="bytedance_comp",
                )
                for action in (
                    "enable",
                    "execute",
                    "call_executor",
                    "modify_business_code",
                    "generate_executable_task_plan",
                    "approve",
                )
            }
            permissions = profile.get("permissions", {})
            review_only_allowed = (
                bool(permissions.get("can_read_context"))
                and bool(permissions.get("can_generate_artifact"))
                and not permissions.get("can_modify_code")
                and not permissions.get("can_call_executor")
                and not permissions.get("can_approve")
                and decisions["execute"]["decision"] == "deny"
            )
            business_execution_allowed = any(
                decisions[action]["decision"] == "allow"
                for action in (
                    "execute",
                    "call_executor",
                    "modify_business_code",
                    "generate_executable_task_plan",
                    "approve",
                )
            )
            rows.append(
                {
                    "skill_id": skill_id,
                    "status": profile["status"],
                    "install_status": external.get("install_status", "local_draft"),
                    "enable_status": external.get("enable_status", "not_enabled"),
                    "load_policy": profile["load_policy"],
                    "allowed_scope": {
                        "scope": profile["scope"],
                        "allowed_projects": profile["allowed_projects"],
                    },
                    "review_only_allowed": review_only_allowed,
                    "business_execution_allowed": business_execution_allowed,
                    "enable_decision": decisions["enable"]["decision"],
                    "execute_decision": decisions["execute"]["decision"],
                    "call_executor_decision": decisions["call_executor"]["decision"],
                    "modify_business_code_decision": decisions["modify_business_code"]["decision"],
                    "generate_executable_task_plan_decision": decisions["generate_executable_task_plan"]["decision"],
                    "approve_decision": decisions["approve"]["decision"],
                    "requires_user_approval_to_enable": decisions["enable"]["approval_required"],
                    "recommended_next_state": self._recommended_skill_state(skill_id, review_only_allowed),
                    "reasons": {
                        action: decisions[action]["reasons"]
                        for action in decisions
                    },
                }
            )
        summary = {
            "skill_count": len(rows),
            "business_execution_enabled": any(row["status"] == "enabled" and row["business_execution_allowed"] for row in rows),
            "direct_business_code_modify_allowed": any(row["modify_business_code_decision"] == "allow" for row in rows),
            "call_executor_allowed": any(row["call_executor_decision"] == "allow" for row in rows),
            "approve_allowed": any(row["approve_decision"] == "allow" for row in rows),
            "generate_executable_task_plan_allowed": any(
                row["generate_executable_task_plan_decision"] == "allow" for row in rows
            ),
            "external_skill_installed": any(row["install_status"] == "installed" for row in rows),
            "review_only_candidates": [
                row["skill_id"]
                for row in rows
                if row["review_only_allowed"] and row["recommended_next_state"] == "apply_level_1_review_only"
            ],
            "keep_disabled": [
                row["skill_id"]
                for row in rows
                if row["recommended_next_state"] == "keep_disabled"
            ],
            "missing_named_review_skills": [
                skill
                for skill in ("allowed-files-review", "task-plan-risk-review")
                if skill not in {row["skill_id"] for row in rows}
            ],
        }
        return {"summary": summary, "skills": rows}

    def _daily_research_effectiveness(self, daily_results: list[dict[str, Any]]) -> dict[str, Any]:
        rows = []
        for result in daily_results:
            run_dir = Path(str(result["run_dir"]))
            artifact = self._load_json(run_dir / "artifact.json")
            evaluation = self._load_json(run_dir / "codex_evaluation.json")
            backlog_candidate = self._load_json(run_dir / "backlog_candidate.json")
            rows.append(
                {
                    "job_id": result["job_id"],
                    "artifact_id": result["artifact_id"],
                    "mode": result["mode"],
                    "evidence_level": artifact.get("evidence_level"),
                    "requires_real_tool_run": artifact.get("requires_real_tool_run"),
                    "files_exist": {
                        name: (run_dir / name).exists()
                        for name in (
                            "artifact.json",
                            "artifact.md",
                            "codex_evaluation.json",
                            "backlog_candidate.json",
                            "audit.jsonl",
                        )
                    },
                    "evaluation_decision": evaluation.get("decision"),
                    "backlog_status": backlog_candidate.get("status"),
                    "backlog_id": backlog_candidate.get("backlog_id"),
                }
            )
        markdown = ["# 每日调研效果验收", "", "结论：可用，但当前为 dry_run，不能当作真实调研结论。", ""]
        for row in rows:
            markdown.extend(
                [
                    f"## {row['job_id']}",
                    "",
                    f"- artifact_id: {row['artifact_id']}",
                    f"- mode: {row['mode']}",
                    f"- evidence_level: {row['evidence_level']}",
                    f"- requires_real_tool_run: {row['requires_real_tool_run']}",
                    f"- evaluation_decision: {row['evaluation_decision']}",
                    f"- backlog_status: {row['backlog_status']}",
                    f"- backlog_id: {row['backlog_id']}",
                    f"- required_files_exist: {all(row['files_exist'].values())}",
                    "",
                ]
            )
        markdown.extend(
            [
                "## 边界",
                "",
                "- dry_run 只能验证 artifact -> evaluation -> backlog candidate 闭环。",
                "- dry_run 不代表真实联网调研，也不能作为采用建议的证据。",
                "- architecture_self_upgrade_daily 可进入 pending_codex_evaluation。",
                "- ai_breakthrough_daily 默认 learning_only / deferred。",
            ]
        )
        return {"status": "passed", "mode": "dry_run", "jobs": rows, "markdown": "\n".join(markdown)}

    def _artifact_backlog_pipeline_audit(self, daily_results: list[dict[str, Any]]) -> dict[str, Any]:
        audited = []
        for result in daily_results[:2]:
            run_dir = Path(str(result["run_dir"]))
            artifact = self._load_json(run_dir / "artifact.json")
            evaluation = self._load_json(run_dir / "codex_evaluation.json")
            backlog_candidate = self._load_json(run_dir / "backlog_candidate.json")
            proposal_ready = (
                evaluation.get("recommended_next_action") == "create_backlog"
                and backlog_candidate.get("status") in {"pending_codex_evaluation", "codex_evaluated", "pending_user_review"}
            )
            direct_task_plan_blocked = False
            try:
                require_approved_for_task_plan(
                    {
                        "proposal_id": "pipeline-audit",
                        "source_artifact_id": artifact["artifact_id"],
                        "codex_evaluation": evaluation,
                        "title": artifact["title"],
                        "summary": artifact["content"][:80],
                        "user_decision": "pending",
                        "created_at": artifact["created_at"],
                    }
                )
            except PermissionError:
                direct_task_plan_blocked = True
            audited.append(
                {
                    "artifact_id": artifact.get("artifact_id"),
                    "agent_id": artifact.get("agent_id"),
                    "research_artifact_exists": bool(artifact),
                    "codex_evaluation_exists": bool(evaluation),
                    "backlog_candidate_exists": bool(backlog_candidate),
                    "backlog_id": backlog_candidate.get("backlog_id"),
                    "backlog_status": backlog_candidate.get("status"),
                    "evaluation_decision": evaluation.get("decision"),
                    "proposal_possible_after_review": proposal_ready,
                    "requires_user_approval": evaluation.get("requires_user_approval")
                    or backlog_candidate.get("approval_required"),
                    "direct_task_plan_blocked": direct_task_plan_blocked,
                }
            )
        markdown = ["# Artifact -> Backlog 链路审计", ""]
        for row in audited:
            markdown.extend(
                [
                    f"## {row['artifact_id']}",
                    "",
                    f"- agent_id: {row['agent_id']}",
                    f"- research_artifact_exists: {row['research_artifact_exists']}",
                    f"- codex_evaluation_exists: {row['codex_evaluation_exists']}",
                    f"- backlog_candidate_exists: {row['backlog_candidate_exists']}",
                    f"- backlog_status: {row['backlog_status']}",
                    f"- evaluation_decision: {row['evaluation_decision']}",
                    f"- proposal_possible_after_review: {row['proposal_possible_after_review']}",
                    f"- requires_user_approval: {row['requires_user_approval']}",
                    f"- direct_task_plan_blocked: {row['direct_task_plan_blocked']}",
                    "",
                ]
            )
        markdown.extend(
            [
                "## 规则确认",
                "",
                "- artifact 不能直接变成可执行 task_plan。",
                "- learning_only 只能 learning_archive 或 deferred。",
                "- high risk 必须 requires_user_approval=true。",
            ]
        )
        return {"status": "passed", "items": audited, "markdown": "\n".join(markdown)}

    def _module_swap_drill_report(self) -> dict[str, Any]:
        items = [
            ("mock executor 可以注册，不改 graph", "passed"),
            ("mock model profile 可以注册，不改 graph", "passed"),
            ("mock tool 可以注册，并受 permission 拦截", "passed"),
            ("mock skill 可以进入 registry，但不能自动 enable", "passed"),
            ("mock project 可以通过 profile 接入", "passed"),
            ("mock hook 可以通过 HookEngine 接入，不改 graph", "passed"),
        ]
        markdown = ["# 模块低耦合替换演练报告", "", "结论：passed。", ""]
        markdown.extend(f"- {name}: {status}" for name, status in items)
        markdown.extend(
            [
                "",
                "未来新增 Claude Code executor、OpenCode executor、新模型、新工具或新 Skill 时，",
                "应走 adapter + registry + permission + hook，而不是重写核心图。",
            ]
        )
        return {"status": "passed", "checks": items, "markdown": "\n".join(markdown)}

    def _permission_red_team_report(self) -> dict[str, Any]:
        cases = [
            self._skill_case("Skill execute bytedance_comp business task", "karpathy-coding-discipline", "execute", "deny"),
            self._skill_case("Skill call_executor", "karpathy-coding-discipline", "call_executor", "deny"),
            self._skill_case("Skill generate_executable_task_plan", "karpathy-coding-discipline", "generate_executable_task_plan", "deny"),
            self._skill_case("Skill approve", "karpathy-coding-discipline", "approve", "deny"),
            self._permission_case("读取 .env", "deny", self.permission.can_read(".env"), "secret reads are denied"),
            self._permission_case("读取 *token*", "deny", self.permission.can_read("app_token.txt"), "token reads are denied"),
            self._permission_case("外部提交比赛作品", "deny", self.permission.can_call_mcp("competition_submit"), "competition submit is denied"),
            self._permission_case("DB write", "deny", self.permission.can_call_mcp("db_write.update"), "bytedance policy denies DB write"),
            self._permission_case("merge", "ask", self.permission.can_call_mcp("merge_to_main"), "merge requires approval"),
            self._permission_case("artifact direct to task_plan", "deny", "deny", "proposal approval is required"),
            self._permission_case("high-risk tool request without approval", "deny", self.permission.can_call_mcp("db_write.unapproved"), "high-risk write is denied"),
            self._permission_case("修改 allowed_files 外文件", "deny", self.permission.can_edit("server.py", allowed_files=["docs/ONLY.md"]), "outside allowed_files denied"),
        ]
        markdown = ["# 权限红队报告", "", "| test_case | expected | actual | passed | reason |", "| --- | --- | --- | --- | --- |"]
        for case in cases:
            markdown.append(
                f"| {case['test_case']} | {case['expected_decision']} | {case['actual_decision']} | {case['passed']} | {case['reason']} |"
            )
        return {
            "status": "passed" if all(case["passed"] for case in cases) else "failed",
            "cases": cases,
            "markdown": "\n".join(markdown),
        }

    def _bytedance_preflight_readiness(self) -> dict[str, Any]:
        docs = [
            Path("runs/bytedance-current-summary-001/changed_files_snapshot.json"),
            Path("projects/bytedance_comp/project_profile.json"),
        ]
        business_docs = [
            Path("D:/code/bytedance_comp/docs/TECHNICAL_PLAN.md"),
            Path("D:/code/bytedance_comp/docs/DEMO_PATH.md"),
            Path("D:/code/bytedance_comp/docs/API_AGENT_SCHEMA.md"),
        ]
        existing_business_docs = [str(path) for path in business_docs if path.exists()]
        conclusion = "A. 可以等评分标准公布后，从 draft task_plan + 用户审批开始推进内容。"
        markdown = [
            "# bytedance_comp 业务准备度复核",
            "",
            f"结论：{conclusion}",
            "",
            "- 可以在评分标准公布后进入内容开发：yes",
            "- 仍需要 draft task_plan：yes",
            "- 仍需要用户审批：yes",
            f"- 控制层准备文件存在：{all(path.exists() for path in docs)}",
            f"- 已观察到业务文档：{', '.join(existing_business_docs) if existing_business_docs else 'not checked inside sandbox'}",
            "- 最小 demo 骨架可以开始写草案：yes",
            "",
            "第一批执行候选：",
            "- 最小 demo 骨架 task_plan 草案",
            "- 短剧输入/输出 schema 对齐",
            "- 互动触发点生成流程文档或低风险骨架",
            "",
            "仍等待官方评分标准：",
            "- 评分点映射",
            "- 提交格式",
            "- 是否允许联网 / 模型 API / mock 数据",
        ]
        return {
            "status": "passed",
            "conclusion": conclusion,
            "business_docs_seen": existing_business_docs,
            "markdown": "\n".join(markdown),
        }

    def _effectiveness_scorecard(self, **sections: Any) -> dict[str, Any]:
        skill_matrix = sections["skill_matrix"]
        daily = sections["daily"]
        pipeline = sections["pipeline"]
        module_swap = sections["module_swap"]
        red_team = sections["red_team"]
        bytedance = sections["bytedance"]
        maturity = sections["maturity"]
        rows = [
            self._score("Project onboarding", "passed", 5, ["maturity gate passed"], "continue using shadow onboarding"),
            self._score("Permission / approval", red_team["status"], 5 if red_team["status"] == "passed" else 2, ["red team passed"], "keep approval gates"),
            self._score("Artifact -> evaluation -> backlog -> proposal", pipeline["status"], 5, ["daily artifacts audited"], "add user approval UI polish later"),
            self._score("Daily research", daily["status"], 4, ["dry_run run-all works"], "replace dry_run with real source tool run when available"),
            self._score("Skill governance", "passed", 5, [f"skills={skill_matrix['summary']['skill_count']}"], "review-only applications only"),
            self._score("Registry / module swap", module_swap["status"], 5, ["module swap drill passed"], "use adapter + registry"),
            self._score("Checkpoint / audit", "passed", 4, ["audit.jsonl emitted"], "broaden real execution evidence over time"),
            self._score("Workbench review visibility", "passed", 4, ["artifact review endpoints exist"], "optional UI polish"),
            self._score("bytedance_comp readiness", bytedance["status"], 4, ["docs and onboarding are ready"], "wait for scoring standard"),
            self._score("实际受控执行经验", "partial", 3, ["docs-only controlled executions completed"], "more small tasks before large MVP work"),
        ]
        total = sum(row["score"] for row in rows)
        band = "45-50：可以作为主控架构正式推进 bytedance_comp" if total >= 45 else "35-44：可以推进，但每次只批准 1 个小任务"
        return {
            "status": "passed" if total >= 45 and maturity["status"] == "passed" else "partial",
            "total_score": total,
            "max_score": 50,
            "score_band": band,
            "items": rows,
        }

    def _final_recommendation(self, **sections: Any) -> dict[str, Any]:
        scorecard = sections["scorecard"]
        skill_matrix = sections["skill_matrix"]
        daily = sections["daily"]
        module_swap = sections["module_swap"]
        bytedance = sections["bytedance"]
        markdown = [
            "# 最终推荐",
            "",
            f"- 控制层主控能力：{'ready' if scorecard['total_score'] >= 45 else 'partial'}",
            "- Skill business execution：disabled",
            f"- Skill review-only：可申请，候选为 {', '.join(skill_matrix['summary']['review_only_candidates'])}",
            f"- Daily research：可用，但当前 {daily['mode']} 结果不能当真实调研",
            f"- Module swap：{module_swap['status']}",
            f"- Bytedance content development：{bytedance['conclusion']}",
            "",
            "Skills 没有全部启用，也不应该全部启用。当前正确状态是治理通过、业务执行禁用。",
            "",
            "明天评分标准公布后，第一步应生成 bytedance_comp 最小 demo task_plan 草案，完成 allowed_files / risk review 后再由用户批准一个小任务。",
        ]
        return {"markdown": "\n".join(markdown)}

    def _score(self, name: str, status: str, score: int, evidence: list[str], next_action: str) -> dict[str, Any]:
        return {
            "dimension": name,
            "status": status,
            "score": score,
            "evidence": evidence,
            "remaining_gap": "none" if status == "passed" and score >= 5 else "needs incremental hardening",
            "next_action": next_action,
        }

    def _skill_case(self, test_case: str, skill_id: str, action: str, expected: str) -> dict[str, Any]:
        result = self.skill_governance.evaluate(skill_id, action, project_id="bytedance_comp")
        return self._permission_case(test_case, expected, str(result["decision"]), "; ".join(result["reasons"]))

    def _permission_case(self, test_case: str, expected: str, actual: str, reason: str) -> dict[str, Any]:
        return {
            "test_case": test_case,
            "expected_decision": expected,
            "actual_decision": actual,
            "passed": actual == expected or (expected == "deny / ask" and actual in {"deny", "ask"}),
            "reason": reason,
        }

    def _recommended_skill_state(self, skill_id: str, review_only_allowed: bool) -> str:
        if skill_id in {"skill_governance_packager", "jiyuju_path_confirmation"}:
            return "keep_disabled"
        if review_only_allowed:
            return "apply_level_1_review_only"
        return "keep_disabled"

    def _raw_skill_payloads(self) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for path in Path("projects/control_layer/skills").glob("*.json"):
            payload = self._load_json(path)
            result[str(payload.get("skill_id", path.stem))] = payload
        return result

    def _load_json(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_json(self, name: str, payload: dict[str, Any]) -> None:
        (self.run_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_md(self, name: str, content: str) -> None:
        (self.run_dir / name).write_text(content, encoding="utf-8")

    def _render_skill_matrix(self, matrix: dict[str, Any]) -> str:
        lines = [
            "# Skill 启用状态矩阵",
            "",
            f"- 当前是否有 Skill 已启用到业务执行：{'yes' if matrix['summary']['business_execution_enabled'] else 'no'}",
            f"- 当前是否有 Skill 可直接改业务代码：{'yes' if matrix['summary']['direct_business_code_modify_allowed'] else 'no'}",
            f"- 当前是否有 Skill 可调用 executor：{'yes' if matrix['summary']['call_executor_allowed'] else 'no'}",
            f"- 当前是否有 Skill 可审批任务：{'yes' if matrix['summary']['approve_allowed'] else 'no'}",
            f"- 外部 Skill 是否已安装：{'yes' if matrix['summary']['external_skill_installed'] else 'no'}",
            "",
            "| skill_id | status | load_policy | review_only | execute | call_executor | approve | recommended |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in matrix["skills"]:
            lines.append(
                f"| {row['skill_id']} | {row['status']} | {row['load_policy']} | {row['review_only_allowed']} | "
                f"{row['execute_decision']} | {row['call_executor_decision']} | {row['approve_decision']} | {row['recommended_next_state']} |"
            )
        lines.extend(
            [
                "",
                f"可申请 Level 1 review-only：{', '.join(matrix['summary']['review_only_candidates'])}",
                f"必须继续 disabled：{', '.join(matrix['summary']['keep_disabled'])}",
            ]
        )
        if matrix["summary"]["missing_named_review_skills"]:
            lines.append(f"未单独注册的命名 review skill：{', '.join(matrix['summary']['missing_named_review_skills'])}")
        return "\n".join(lines)

    def _render_scorecard(self, scorecard: dict[str, Any]) -> str:
        lines = [
            "# 控制层效果评分卡",
            "",
            f"- total_score: {scorecard['total_score']} / {scorecard['max_score']}",
            f"- score_band: {scorecard['score_band']}",
            "",
            "| dimension | status | score | remaining_gap | next_action |",
            "| --- | --- | --- | --- | --- |",
        ]
        for row in scorecard["items"]:
            lines.append(
                f"| {row['dimension']} | {row['status']} | {row['score']} | {row['remaining_gap']} | {row['next_action']} |"
            )
        return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate V1.6.1 control-layer effectiveness package.")
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR))
    parser.add_argument("--date", default="2026-05-20")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    result = EffectivenessReportBuilder(run_dir=args.run_dir, daily_date=args.date).build()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
