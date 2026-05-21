from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator.architecture_backlog import ArchitectureBacklogStore
from orchestrator.audit import utc_now


LEDGER_ID = "control-layer-evolution-ledger"
DEFAULT_RUN_DIR = Path("runs/evolution-ledger-001")
DEFAULT_SCAN_DIRS = [
    "runs/daily_research",
    "runs/real-web-self-upgrade-001",
    "runs/control-layer-maturity-001",
    "runs/control-layer-hardening-001",
    "runs/task-acquisition-hardening-001",
    "runs/tool-integration-readiness-001",
    "runs/connector-auth-health-001",
    "runs/github-tool-source-split-001",
    "runs/github-repo-read-gate-001",
]

ALLOWED_CANDIDATE_DECISIONS = {
    "accept_to_backlog",
    "defer",
    "reject",
    "needs_more_evidence",
}

DECISION_TO_STATUS = {
    "accept_to_backlog": "accepted_to_backlog",
    "defer": "deferred",
    "reject": "rejected",
    "needs_more_evidence": "pending_more_evidence",
}

DECISION_TO_USER_DECISION = {
    "accept_to_backlog": "approved_for_backlog",
    "defer": "deferred",
    "reject": "rejected",
    "needs_more_evidence": "needs_more_evidence",
}

DECISION_TO_NEXT_ACTION = {
    "accept_to_backlog": "create_proposal_draft_when_user_requests",
    "defer": "revisit_after_byttedance_comp_milestone_or_next_control_layer_review",
    "reject": "archived",
    "needs_more_evidence": "schedule_research_followup",
}

DEFAULT_CANDIDATE_DECISIONS = {
    "agent_session_audit_standardization": "accept_to_backlog",
    "project_tool_allowlist_registry": "accept_to_backlog",
    "agent_activity_workbench_card": "defer",
    "governance_policy_views": "defer",
    "daily_research_source_evidence_quality_gate": "accept_to_backlog",
}

REAL_WEB_CANDIDATE_REVIEW_ITEMS: list[dict[str, Any]] = [
    {
        "decision_key": "agent_session_audit_standardization",
        "candidate_id": "real-web-self-upgrade-001-candidate-001",
        "backlog_id": "arch-backlog-20260521-001",
        "title": "Agent session audit 标准化",
        "summary": "统一 agent session、tool request、approval、artifact、evaluation、task envelope 的审计字段和回放线索。",
        "source_refs": ["https://www.autodevops.ai/", "https://xians.ai/", "https://www.firstops.dev/"],
        "evidence_level": "medium",
        "risk_level": "medium",
        "expected_benefit": "直接增强 task_intake、task_dispatcher、audit、checkpoint 的证据链稳定性。",
        "implementation_cost": "medium",
        "coupling_risk": "medium",
        "recommended_decision": "accept_to_backlog",
        "recommendation_reason": "价值高、风险中等，可先从文档和 schema 开始，不直接改执行逻辑。",
    },
    {
        "decision_key": "project_tool_allowlist_registry",
        "candidate_id": "real-web-self-upgrade-001-candidate-002",
        "backlog_id": "arch-backlog-20260521-002",
        "title": "Project-level tool / MCP allowlist registry",
        "summary": "为不同项目维护工具 / MCP allowlist，隔离 project_profile、permission_policy 和 tool_source_registry 的项目级使用边界。",
        "source_refs": ["https://www.governsai.com/", "https://aberon.ai/", "https://operatorboard.dev/"],
        "evidence_level": "medium",
        "risk_level": "high",
        "expected_benefit": "提升多项目工具隔离能力，降低工具权限跨项目污染风险。",
        "implementation_cost": "medium",
        "coupling_risk": "high",
        "recommended_decision": "accept_to_backlog",
        "recommendation_reason": "与现有 profile、permission、tool registry 高度相关，但实现前必须拆小任务并审批。",
    },
    {
        "decision_key": "agent_activity_workbench_card",
        "candidate_id": "real-web-self-upgrade-001-candidate-003",
        "backlog_id": "arch-backlog-20260521-003",
        "title": "Agent activity workbench card",
        "summary": "在工作台展示 agent activity、tool request、artifact、backlog 与审核状态。",
        "source_refs": ["https://operatorboard.dev/", "https://xians.ai/", "https://cordum.io/"],
        "evidence_level": "medium",
        "risk_level": "medium",
        "expected_benefit": "提升用户可见性，减少控制层状态分散在多个 JSON/MD 文件中的摩擦。",
        "implementation_cost": "medium",
        "coupling_risk": "medium",
        "recommended_decision": "defer",
        "recommendation_reason": "有用但偏 UI / 可视化，优先级低于审计和工具 allowlist。",
    },
    {
        "decision_key": "governance_policy_views",
        "candidate_id": "real-web-self-upgrade-001-candidate-004",
        "backlog_id": "arch-backlog-20260521-004",
        "title": "Governance policy views",
        "summary": "把 approval、permission、tool scope、denied action、auth health、Skill review-only 状态组织成可审核视图。",
        "source_refs": ["https://intellios.app/", "https://www.governsai.com/", "https://aberon.ai/"],
        "evidence_level": "medium",
        "risk_level": "medium",
        "expected_benefit": "让治理策略更容易被用户审核和解释。",
        "implementation_cost": "medium",
        "coupling_risk": "medium",
        "recommended_decision": "defer",
        "recommendation_reason": "有价值，但会增加治理文档复杂度，可等 bytedance_comp 稳定后再做。",
    },
    {
        "decision_key": "daily_research_source_evidence_quality_gate",
        "candidate_id": "real-web-self-upgrade-001-candidate-005",
        "backlog_id": "arch-backlog-20260521-005",
        "title": "Daily research source evidence quality gate",
        "summary": "强化 daily research 的 evidence_level、freshness、confidence、unsupported_claims 和 human review 闸门。",
        "source_refs": ["https://cordum.io/", "https://www.occp.ai/", "https://agentoven.dev/"],
        "evidence_level": "medium",
        "risk_level": "medium",
        "expected_benefit": "防止真实联网结果污染 backlog，强化 RC-4 / RC-5 自升级闭环。",
        "implementation_cost": "low",
        "coupling_risk": "medium",
        "recommended_decision": "accept_to_backlog",
        "recommendation_reason": "与真实工具、自升级、artifact review 强相关，适合优先进入 backlog。",
    },
]


BACKFILL_NODES: list[dict[str, Any]] = [
    {
        "entry_id": "v1.4-jiyuju-onboarding",
        "date": "2026-05-18",
        "title": "V1.4.x jiyuju onboarding and docs constraint execution",
        "summary": "吉鱼局完成项目接入、shadow onboarding、MVP 约束文档落地、路径确认和数据库 schema 文档任务。",
        "status": "tested",
        "evidence": ["runs/jiyuju-onboarding-001", "runs/jiyuju-docs-constraints-001", "runs/jiyuju-path-confirm-001"],
        "changed_files": ["D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md", "D:/code/road_to_boss/database/items.schema.json", "D:/code/road_to_boss/database/README.md"],
        "test_result": "passed",
        "business_repo_modified": True,
        "can_be_released": False,
    },
    {
        "entry_id": "v1.5-bytedance-onboarding",
        "date": "2026-05-20",
        "title": "V1.5.x bytedance_comp onboarding and documentation preparation",
        "summary": "字节比赛项目完成 shadow onboarding、范围边界文档、技术方案、演示路径和 API / Agent Schema 文档准备。",
        "status": "tested",
        "evidence": ["runs/bytedance-comp-onboarding-001", "runs/bytedance-comp-scope-doc-001", "runs/bytedance-tech-plan-001", "runs/bytedance-api-agent-schema-001"],
        "changed_files": ["D:/code/bytedance_comp/docs/COMPETITION_SCOPE_AND_BOUNDARIES.md", "D:/code/bytedance_comp/docs/TECHNICAL_PLAN.md", "D:/code/bytedance_comp/docs/DEMO_PATH.md"],
        "test_result": "passed",
        "business_repo_modified": True,
        "can_be_released": False,
    },
    {
        "entry_id": "v1.6.0-maturity-gate",
        "date": "2026-05-20",
        "title": "V1.6.0 maturity gate",
        "summary": "建立控制层成熟度闸门，判断项目接入、权限审批、artifact/backlog、daily research、Skill governance、module swap 和 audit 是否成熟。",
        "status": "tested",
        "evidence": ["runs/control-layer-maturity-001/maturity_gate_report.md"],
        "changed_files": ["orchestrator/maturity_gate.py", "docs/CONTROL_LAYER_MATURITY_GATE.md"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.1-effectiveness",
        "date": "2026-05-20",
        "title": "V1.6.1 control-layer effectiveness scorecard",
        "summary": "生成控制层效果验收包，评估 Skill 状态、daily research、artifact/backlog pipeline、module swap 和 bytedance preflight。",
        "status": "tested",
        "evidence": ["runs/control-layer-effectiveness-001"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.2-hardening",
        "date": "2026-05-20",
        "title": "V1.6.2 review-only Skill hardening",
        "summary": "启用 Level 1 review-only Skill 演练，并验证 Skill 仍不能 execute、call executor、approve 或修改业务代码。",
        "status": "tested",
        "evidence": ["runs/control-layer-hardening-001/hardening_report.md"],
        "changed_files": ["orchestrator/skill_review_runner.py", "orchestrator/checkpoint_replay.py"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.3-task-acquisition",
        "date": "2026-05-20",
        "title": "V1.6.3 task acquisition and dispatcher hardening",
        "summary": "验证 user request、approved task plan、approved proposal、daily research、workbench action 和 retry 六类任务来源的标准化、入队、claim、retry 和 audit。",
        "status": "tested",
        "evidence": ["runs/task-acquisition-hardening-001"],
        "changed_files": ["orchestrator/task_intake.py", "orchestrator/task_dispatcher.py", "orchestrator/task_envelope.py"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.4-tool-readiness",
        "date": "2026-05-20",
        "title": "V1.6.4 tool integration readiness",
        "summary": "建立真实工具接入前置层，包括 tool source registry、cache、dedup、source evidence、observability 和 real-tool gate。",
        "status": "tested",
        "evidence": ["runs/tool-integration-readiness-001"],
        "changed_files": ["orchestrator/tool_source_registry.py", "orchestrator/tool_result_cache.py", "orchestrator/source_deduper.py", "orchestrator/tool_observability.py"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.5-real-tool-request",
        "date": "2026-05-20",
        "title": "V1.6.5 real tool request pending drill",
        "summary": "生成一次真实工具请求并停在 approval inbox，不执行真实联网。",
        "status": "tested",
        "evidence": ["runs/real-tool-approval-drill-001/tool_request.json"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.6-github-failsafe",
        "date": "2026-05-20",
        "title": "V1.6.6 github_search token_expired fail-safe",
        "summary": "approve_once github_search 返回 401 token_expired，控制层没有重试、没有换工具、没有伪造结果。",
        "status": "tested",
        "evidence": ["runs/real-tool-retry-github-001", "runs/real-tool-approval-drill-001"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.7-connector-auth-health",
        "date": "2026-05-20",
        "title": "V1.6.7 connector auth health gate",
        "summary": "补充 connector auth health gate，区分 unhealthy、expired、unknown、disabled 和 stale 状态。",
        "status": "tested",
        "evidence": ["runs/connector-auth-health-001"],
        "changed_files": ["orchestrator/connector_auth_health.py"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.8-github-diagnosis",
        "date": "2026-05-20",
        "title": "V1.6.8 GitHub connector credential provenance diagnosis",
        "summary": "诊断 ChatGPT/Codex GitHub Connector 与本地 github_search 是否共享认证来源，识别 repo read 与 public search 混淆。",
        "status": "tested",
        "evidence": ["runs/github-connector-diagnosis-001"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.9-github-tool-source-split",
        "date": "2026-05-20",
        "title": "V1.6.9 GitHub tool source split",
        "summary": "将 github_search 拆分为 github_repo_read、github_public_search、github_pr_review 和 github_action_codex，并废弃旧 github_search。",
        "status": "tested",
        "evidence": ["runs/github-tool-source-split-001", "docs/GITHUB_TOOL_SOURCE_MATRIX.md"],
        "changed_files": ["orchestrator/tool_source_registry.py", "orchestrator/connector_auth_health.py"],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.10-github-repo-read-gate",
        "date": "2026-05-20",
        "title": "V1.6.10 github_repo_read request gate",
        "summary": "验证 github_repo_read request gate，未审批时不读取仓库，github_public_search expired 不污染 repo read。",
        "status": "tested",
        "evidence": ["runs/github-repo-read-gate-001"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
    {
        "entry_id": "v1.6.12-real-web-self-upgrade",
        "date": "2026-05-20",
        "title": "V1.6.12 real web self-upgrade run",
        "summary": "执行一次 approve_once web_search，生成 tool_result、source_evidence、cache、observability、research_artifact、codex_evaluation 和 backlog_candidate。",
        "status": "tested",
        "evidence": ["runs/real-web-self-upgrade-001"],
        "changed_files": [],
        "test_result": "passed",
        "business_repo_modified": False,
        "can_be_released": True,
    },
]


def _entry(
    *,
    entry_id: str,
    date: str,
    source_type: str,
    source_ref: str,
    title: str,
    summary: str,
    status: str = "observed",
    decision: str = "pending",
    evidence_level: str = "medium",
    risk_level: str = "medium",
    requires_user_approval: bool = True,
    user_decision: str = "pending",
    parent_entry_ids: list[str] | None = None,
    changed_files: list[str] | None = None,
    test_results: list[str] | None = None,
    notes: str = "",
    project_id: str = "control_layer",
) -> dict[str, Any]:
    return {
        "entry_id": entry_id,
        "date": date,
        "source_type": source_type,
        "source_ref": source_ref,
        "project_id": project_id,
        "title": title,
        "summary": summary,
        "parent_entry_ids": parent_entry_ids or [],
        "child_entry_ids": [],
        "status": status,
        "decision": decision,
        "evidence_level": evidence_level,
        "risk_level": risk_level,
        "requires_user_approval": requires_user_approval,
        "user_decision": user_decision,
        "used_in": [],
        "changed_files": changed_files or [],
        "test_results": test_results or [],
        "release_snapshot_id": None,
        "notes": notes,
        "orphan": False,
    }


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return default


def _status_from_backlog(status: str) -> str:
    if status in {"pending_codex_evaluation", "codex_evaluated"}:
        return "pending_evaluation"
    if status == "pending_user_review":
        return "accepted_to_backlog"
    if status == "accepted":
        return "approved"
    if status == "converted_to_proposal":
        return "proposal_created"
    if status == "converted_to_task_plan":
        return "approved"
    if status in {"rejected", "deferred", "archived"}:
        return status if status != "archived" else "archived"
    return "candidate"


@dataclass(frozen=True)
class EvolutionLedgerBuilder:
    root: Path = Path(".")
    run_dir: Path = DEFAULT_RUN_DIR
    backlog_path: Path = Path("runs/pro_agents/architecture_backlog.jsonl")

    def build(self) -> dict[str, Any]:
        entries: list[dict[str, Any]] = []
        entries.extend(self._backfill_entries())
        entries.extend(self._scan_run_directories())
        entries.extend(self._scan_real_web_run())
        entries.extend(self._scan_architecture_backlog())
        entries.extend(self._scan_release_snapshots())
        self._link_entries(entries)
        return {
            "ledger_id": LEDGER_ID,
            "version": "1.0",
            "generated_at": utc_now(),
            "entries": entries,
            "missing_sources": self._missing_sources(),
            "summary": {
                "entry_count": len(entries),
                "backlog_count": len([entry for entry in entries if entry["source_type"] == "backlog"]),
                "release_snapshot_count": len([entry for entry in entries if entry["source_type"] == "release_snapshot"]),
            },
        }

    def write_reports(self) -> dict[str, Any]:
        ledger = self.build()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "evolution_ledger.json").write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (self.run_dir / "evolution_ledger.md").write_text(
            render_ledger_markdown(ledger),
            encoding="utf-8",
        )
        adoption_records = self.build_adoption_records()
        with (self.run_dir / "adoption_records.jsonl").open("w", encoding="utf-8") as handle:
            for record in adoption_records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return ledger

    def build_adoption_records(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for item in ArchitectureBacklogStore(self.root / self.backlog_path).list():
            current_status = _status_from_backlog(str(item.get("status", "")))
            records.append(
                {
                    "candidate_id": str(item.get("source_artifact_id", "")),
                    "source_artifact_id": str(item.get("source_artifact_id", "")),
                    "title": str(item.get("title", "")),
                    "current_status": current_status,
                    "why": str(item.get("approval_reason") or "Tracked in architecture backlog for review."),
                    "used_in_modules": [],
                    "used_in_tasks": [],
                    "changed_files": [],
                    "test_evidence": [],
                    "release_snapshot_id": None,
                    "notes": (
                        "进入候选 != 已采用；进入 backlog != 已实现；生成 proposal != 已批准；"
                        "写入 task_plan != 已执行；执行完成 != 已 release。"
                    ),
                }
            )
        return records

    def validate(self) -> dict[str, Any]:
        ledger_path = self.run_dir / "evolution_ledger.json"
        if not ledger_path.exists():
            return {"ok": False, "errors": [f"missing {ledger_path}"], "warnings": []}
        ledger = _read_json(ledger_path, {})
        result = validate_ledger(ledger)
        adoption_path = self.run_dir / "adoption_records.jsonl"
        if not adoption_path.exists():
            result["errors"].append(f"missing {adoption_path}")
            result["ok"] = False
        return result

    def _backfill_entries(self) -> list[dict[str, Any]]:
        entries = []
        for node in BACKFILL_NODES:
            entries.append(
                _entry(
                    entry_id=node["entry_id"],
                    date=node["date"],
                    source_type="manual_review",
                    source_ref=", ".join(node["evidence"]),
                    title=node["title"],
                    summary=node["summary"],
                    status=node["status"],
                    decision="accept",
                    evidence_level="medium",
                    risk_level="medium",
                    requires_user_approval=False,
                    user_decision="not_required",
                    changed_files=list(node["changed_files"]),
                    test_results=[str(node["test_result"])],
                    notes=(
                        f"business_repo_modified={node['business_repo_modified']}; "
                        f"can_be_released={node['can_be_released']}"
                    ),
                )
            )
        return entries

    def _scan_run_directories(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for source in DEFAULT_SCAN_DIRS:
            path = self.root / source
            entries.append(
                _entry(
                    entry_id=f"run-dir-{source.replace('/', '-').replace('_', '-')}",
                    date="2026-05-21",
                    source_type="daily_research" if source == "runs/daily_research" else "manual_review",
                    source_ref=source,
                    title=f"Run source: {source}",
                    summary="Found run directory." if path.exists() else "Run directory missing; recorded for traceability.",
                    status="observed" if path.exists() else "deferred",
                    decision="pending",
                    evidence_level="low" if not path.exists() else "medium",
                    risk_level="low",
                    requires_user_approval=False,
                    user_decision="not_required",
                    notes="missing=true" if not path.exists() else "",
                )
            )
        return entries

    def _scan_real_web_run(self) -> list[dict[str, Any]]:
        run = self.root / "runs/real-web-self-upgrade-001"
        if not run.exists():
            return []
        evaluation = _read_json(run / "codex_evaluation.json", {})
        candidate_payload = _read_json(run / "backlog_candidate.json", {})
        candidates = list(candidate_payload.get("candidates") or [])
        entries = [
            _entry(
                entry_id="tool-result-real-web-self-upgrade-001",
                date="2026-05-20",
                source_type="tool_result",
                source_ref="runs/real-web-self-upgrade-001/tool_result.json",
                title="V1.6.12 real web_search tool result",
                summary="Single approved web_search run for control-layer self-upgrade research.",
                status="observed",
                decision="pending",
                evidence_level="medium",
                risk_level="low",
                requires_user_approval=False,
                user_decision="not_required",
            ),
            _entry(
                entry_id="artifact-real-web-self-upgrade-001",
                date="2026-05-20",
                source_type="daily_research",
                source_ref="runs/real-web-self-upgrade-001/research_artifact.json",
                title="Real web self-upgrade research artifact",
                summary="Research artifact created by architecture_self_upgrade_scout from real web_search results.",
                parent_entry_ids=["tool-result-real-web-self-upgrade-001"],
                status="observed",
                decision="pending",
                evidence_level="medium",
                risk_level="medium",
                requires_user_approval=True,
            ),
            _entry(
                entry_id="evaluation-real-web-self-upgrade-001",
                date="2026-05-20",
                source_type="manual_review",
                source_ref="runs/real-web-self-upgrade-001/codex_evaluation.json",
                title="Codex evaluation for real web self-upgrade artifact",
                summary=str(evaluation.get("rationale") or "Codex evaluation created."),
                parent_entry_ids=["artifact-real-web-self-upgrade-001"],
                status="pending_evaluation",
                decision=str(evaluation.get("decision") or "pending").replace("partially_accept", "partially_accept"),
                evidence_level="medium",
                risk_level=str(evaluation.get("risk_level") or "medium"),
                requires_user_approval=bool(evaluation.get("requires_user_approval", True)),
            ),
        ]
        for idx, candidate in enumerate(candidates, start=1):
            candidate_id = str(candidate.get("candidate_id") or f"real-web-self-upgrade-001-candidate-{idx:03d}")
            entries.append(
                _entry(
                    entry_id=f"candidate-{candidate_id}",
                    date="2026-05-20",
                    source_type="backlog",
                    source_ref=candidate_id,
                    title=str(candidate.get("title") or candidate_id),
                    summary=str(candidate.get("summary") or ""),
                    parent_entry_ids=["evaluation-real-web-self-upgrade-001"],
                    status="candidate",
                    decision="pending",
                    evidence_level="medium",
                    risk_level=str(candidate.get("risk_level") or "medium"),
                    requires_user_approval=bool(candidate.get("requires_user_approval", True)),
                )
            )
        return entries

    def _scan_architecture_backlog(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for item in ArchitectureBacklogStore(self.root / self.backlog_path).list():
            source_artifact_id = str(item.get("source_artifact_id", ""))
            parent = f"candidate-{source_artifact_id}"
            parent_ids = [parent] if source_artifact_id.startswith("real-web-self-upgrade-001-candidate") else []
            entries.append(
                _entry(
                    entry_id=f"backlog-{item.get('backlog_id')}",
                    date=str(item.get("created_at", ""))[:10] or "2026-05-21",
                    source_type="backlog",
                    source_ref=str(item.get("backlog_id", "")),
                    title=str(item.get("title", "")),
                    summary=str(item.get("summary", "")),
                    parent_entry_ids=parent_ids,
                    status=_status_from_backlog(str(item.get("status", ""))),
                    decision=str(item.get("codex_decision", "pending")).replace("partially_accepted", "partially_accept"),
                    evidence_level="medium",
                    risk_level=str(item.get("danger_level", "medium")),
                    requires_user_approval=bool(item.get("approval_required", True)),
                    user_decision=str(item.get("user_decision", "pending")),
                    notes=f"current_status={item.get('status')}; next_action={item.get('next_action')}",
                )
            )
        return entries

    def _scan_release_snapshots(self) -> list[dict[str, Any]]:
        root = self.root / "runs/release-snapshots"
        if not root.exists():
            return []
        entries: list[dict[str, Any]] = []
        for snapshot_dir in sorted(path for path in root.iterdir() if path.is_dir()):
            payload = _read_json(snapshot_dir / "release_snapshot.json", {})
            version = str(payload.get("version") or snapshot_dir.name)
            entries.append(
                _entry(
                    entry_id=f"release-snapshot-{version}",
                    date=str(payload.get("generated_at", ""))[:10] or "2026-05-21",
                    source_type="release_snapshot",
                    source_ref=str(snapshot_dir),
                    title=f"Release snapshot {version}",
                    summary="Release snapshot checklist generated; no git mutation was executed.",
                    status="candidate",
                    decision="pending",
                    evidence_level="medium",
                    risk_level="medium",
                    requires_user_approval=True,
                    user_decision=str(payload.get("user_approval_status") or "pending"),
                    notes=(
                        f"commit_candidate={payload.get('commit_candidate')}; "
                        f"tag_candidate={payload.get('tag_candidate')}; auto_push={payload.get('auto_push')}"
                    ),
                )
            )
        return entries

    def _missing_sources(self) -> list[str]:
        return [source for source in DEFAULT_SCAN_DIRS if not (self.root / source).exists()]

    def _link_entries(self, entries: list[dict[str, Any]]) -> None:
        by_id = {entry["entry_id"]: entry for entry in entries}
        for entry in entries:
            missing = [parent for parent in entry["parent_entry_ids"] if parent not in by_id]
            if missing:
                entry["orphan"] = True
                entry["notes"] = f"{entry['notes']} orphan_missing_parents={missing}".strip()
            for parent in entry["parent_entry_ids"]:
                if parent in by_id and entry["entry_id"] not in by_id[parent]["child_entry_ids"]:
                    by_id[parent]["child_entry_ids"].append(entry["entry_id"])


def validate_ledger(ledger: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    entries = list(ledger.get("entries") or [])
    by_id = {entry.get("entry_id"): entry for entry in entries}
    for entry in entries:
        entry_id = str(entry.get("entry_id", ""))
        source_type = str(entry.get("source_type", ""))
        parent_ids = [str(item) for item in entry.get("parent_entry_ids", [])]
        for parent_id in parent_ids:
            if parent_id not in by_id:
                warnings.append(f"{entry_id}: orphan parent {parent_id}")
        if source_type == "implementation":
            parent_types = {str(by_id.get(parent, {}).get("source_type", "")) for parent in parent_ids}
            if "task_plan" not in parent_types:
                errors.append(f"{entry_id}: implementation must trace to task_plan")
        if source_type == "task_plan":
            user_decision = str(entry.get("user_decision", "pending"))
            if user_decision not in {"approved", "not_required"}:
                errors.append(f"{entry_id}: task_plan requires user approval")
            parent_types = {str(by_id.get(parent, {}).get("source_type", "")) for parent in parent_ids}
            if "daily_research" in parent_types:
                errors.append(f"{entry_id}: daily research artifact cannot directly become task_plan")
            if "backlog" in parent_types and not any(
                str(by_id.get(parent, {}).get("status", "")) in {"proposal_created", "approved"} for parent in parent_ids
            ):
                errors.append(f"{entry_id}: backlog candidate cannot directly become task_plan")
    return {
        "ok": not errors,
        "entry_count": len(entries),
        "errors": errors,
        "warnings": warnings,
    }


def build_user_candidate_review(decisions: dict[str, str] | None = None) -> dict[str, Any]:
    decisions = decisions or {}
    items: list[dict[str, Any]] = []
    for item in REAL_WEB_CANDIDATE_REVIEW_ITEMS:
        applied = decisions.get(item["decision_key"])
        if applied is not None and applied not in ALLOWED_CANDIDATE_DECISIONS:
            raise ValueError(f"unsupported decision for {item['decision_key']}: {applied}")
        review = dict(item)
        review["available_user_decisions"] = sorted(ALLOWED_CANDIDATE_DECISIONS)
        review["user_decision"] = applied or "pending"
        review["decision_applied"] = applied is not None
        items.append(review)
    return {
        "review_id": "real-web-self-upgrade-candidate-review",
        "source_run": "runs/real-web-self-upgrade-001",
        "created_at": utc_now(),
        "decisions_provided": bool(decisions),
        "items": items,
        "forbidden_decisions": [
            "implement_now",
            "generate_task_plan_now",
            "auto_apply",
            "auto_merge",
        ],
    }


def apply_user_candidate_decisions(
    *,
    run_dir: Path = DEFAULT_RUN_DIR,
    decisions: dict[str, str] | None = None,
) -> dict[str, Any]:
    decisions = decisions or DEFAULT_CANDIDATE_DECISIONS
    for key, decision in decisions.items():
        if decision not in ALLOWED_CANDIDATE_DECISIONS:
            raise ValueError(f"unsupported decision for {key}: {decision}")
    run_dir.mkdir(parents=True, exist_ok=True)
    review = build_user_candidate_review(decisions)
    (run_dir / "user_candidate_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "user_candidate_review.md").write_text(
        render_user_candidate_review(review),
        encoding="utf-8",
    )

    decision_update = {
        "update_id": "real-web-self-upgrade-candidate-decision-update",
        "created_at": utc_now(),
        "decisions": decisions,
        "proposal_created": False,
        "task_plan_created": False,
        "business_repo_modified": False,
    }
    (run_dir / "adoption_decision_update.json").write_text(
        json.dumps(decision_update, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    adoption_records = _read_jsonl(run_dir / "adoption_records.jsonl")
    updated_adoption = update_adoption_records(adoption_records, decisions)
    with (run_dir / "adoption_records.updated.jsonl").open("w", encoding="utf-8") as handle:
        for record in updated_adoption:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    ledger = _read_json(run_dir / "evolution_ledger.json", {"entries": []})
    updated_ledger = update_ledger_with_decisions(ledger, decisions)
    (run_dir / "evolution_ledger.updated.json").write_text(
        json.dumps(updated_ledger, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "evolution_ledger_update_report.md").write_text(
        render_update_report(review, decisions),
        encoding="utf-8",
    )
    _append_audit(run_dir / "audit.jsonl", decision_update)
    return {
        "ok": True,
        "decisions": decisions,
        "accepted": [key for key, decision in decisions.items() if decision == "accept_to_backlog"],
        "deferred": [key for key, decision in decisions.items() if decision == "defer"],
        "rejected": [key for key, decision in decisions.items() if decision == "reject"],
        "needs_more_evidence": [key for key, decision in decisions.items() if decision == "needs_more_evidence"],
        "proposal_created": False,
        "task_plan_created": False,
        "business_repo_modified": False,
    }


def update_adoption_records(records: list[dict[str, Any]], decisions: dict[str, str]) -> list[dict[str, Any]]:
    by_candidate = {item["candidate_id"]: item for item in REAL_WEB_CANDIDATE_REVIEW_ITEMS}
    candidate_to_key = {item["candidate_id"]: item["decision_key"] for item in REAL_WEB_CANDIDATE_REVIEW_ITEMS}
    updated: list[dict[str, Any]] = []
    seen_candidates: set[str] = set()
    for record in records:
        candidate_id = str(record.get("candidate_id", ""))
        key = candidate_to_key.get(candidate_id)
        if key and key in decisions:
            decision = decisions[key]
            item = by_candidate[candidate_id]
            record = dict(record)
            record["title"] = item["title"]
            record["current_status"] = DECISION_TO_STATUS[decision]
            record["why"] = item["recommendation_reason"]
            record["user_decision"] = DECISION_TO_USER_DECISION[decision]
            record["next_action"] = DECISION_TO_NEXT_ACTION[decision]
            record["notes"] = _adoption_boundary_note()
            seen_candidates.add(candidate_id)
        updated.append(record)
    for item in REAL_WEB_CANDIDATE_REVIEW_ITEMS:
        if item["candidate_id"] in seen_candidates:
            continue
        decision = decisions.get(item["decision_key"])
        if not decision:
            continue
        updated.append(
            {
                "candidate_id": item["candidate_id"],
                "source_artifact_id": item["candidate_id"],
                "title": item["title"],
                "current_status": DECISION_TO_STATUS[decision],
                "why": item["recommendation_reason"],
                "user_decision": DECISION_TO_USER_DECISION[decision],
                "next_action": DECISION_TO_NEXT_ACTION[decision],
                "used_in_modules": [],
                "used_in_tasks": [],
                "changed_files": [],
                "test_evidence": [],
                "release_snapshot_id": None,
                "notes": _adoption_boundary_note(),
            }
        )
    return updated


def update_ledger_with_decisions(ledger: dict[str, Any], decisions: dict[str, str]) -> dict[str, Any]:
    updated = json.loads(json.dumps(ledger, ensure_ascii=False))
    entries = list(updated.get("entries") or [])
    candidate_ids: dict[str, str] = {}
    backlog_ids: dict[str, str] = {}
    for item in REAL_WEB_CANDIDATE_REVIEW_ITEMS:
        candidate_ids[item["candidate_id"]] = item["decision_key"]
        backlog_ids[item["backlog_id"]] = item["decision_key"]
    for entry in entries:
        source_ref = str(entry.get("source_ref", ""))
        key = candidate_ids.get(source_ref) or backlog_ids.get(source_ref)
        if not key or key not in decisions:
            continue
        decision = decisions[key]
        entry["status"] = DECISION_TO_STATUS[decision]
        entry["decision"] = "accept" if decision == "accept_to_backlog" else ("defer" if decision == "defer" else ("reject" if decision == "reject" else "pending"))
        entry["user_decision"] = DECISION_TO_USER_DECISION[decision]
        entry["notes"] = f"{entry.get('notes', '')} user_review_decision={decision}; next_action={DECISION_TO_NEXT_ACTION[decision]}".strip()
    updated["updated_at"] = utc_now()
    updated["decision_update"] = {
        "source": "V1.6.14 user candidate review",
        "decisions": decisions,
        "proposal_created": False,
        "task_plan_created": False,
    }
    return updated


def render_user_candidate_review(review: dict[str, Any]) -> str:
    lines = [
        "# V1.6.14 架构候选项用户审核",
        "",
        "本文件用于审核 V1.6.12 真实 web_search 产生的 5 个 architecture backlog candidate。",
        "",
        "可选决策仅限：",
        "",
        "```text",
        "accept_to_backlog",
        "defer",
        "reject",
        "needs_more_evidence",
        "```",
        "",
        "禁止决策：`implement_now`、`generate_task_plan_now`、`auto_apply`、`auto_merge`。",
        "",
    ]
    for idx, item in enumerate(review["items"], start=1):
        lines.extend(
            [
                f"## {idx}. {item['title']}",
                "",
                f"- candidate_id: `{item['candidate_id']}`",
                f"- backlog_id: `{item['backlog_id']}`",
                f"- evidence_level: `{item['evidence_level']}`",
                f"- risk_level: `{item['risk_level']}`",
                f"- implementation_cost: `{item['implementation_cost']}`",
                f"- coupling_risk: `{item['coupling_risk']}`",
                f"- recommended_decision: `{item['recommended_decision']}`",
                f"- user_decision: `{item['user_decision']}`",
                "",
                f"summary: {item['summary']}",
                "",
                f"expected_benefit: {item['expected_benefit']}",
                "",
                f"recommendation_reason: {item['recommendation_reason']}",
                "",
                "source_refs:",
            ]
        )
        lines.extend(f"- {source}" for source in item["source_refs"])
        lines.append("")
    return "\n".join(lines)


def render_update_report(review: dict[str, Any], decisions: dict[str, str]) -> str:
    groups = {
        "accept_to_backlog": [],
        "defer": [],
        "reject": [],
        "needs_more_evidence": [],
    }
    for item in review["items"]:
        decision = decisions.get(item["decision_key"])
        if decision:
            groups[decision].append(item["title"])
    lines = [
        "# V1.6.14 Adoption Decision Update Report",
        "",
        "## 接受进入 backlog",
        "",
    ]
    lines.extend(f"- {title}" for title in groups["accept_to_backlog"] or ["无"])
    lines.extend(["", "## Deferred", ""])
    lines.extend(f"- {title}" for title in groups["defer"] or ["无"])
    lines.extend(["", "## Rejected", ""])
    lines.extend(f"- {title}" for title in groups["reject"] or ["无"])
    lines.extend(["", "## Needs More Evidence", ""])
    lines.extend(f"- {title}" for title in groups["needs_more_evidence"] or ["无"])
    lines.extend(
        [
            "",
            "## 边界确认",
            "",
            "- proposal_created: false",
            "- task_plan_created: false",
            "- business_repo_modified: false",
            "- adoption_records updated: true",
            "- evolution_ledger updated: true",
            "- current RC status: RC-4.2 / RC-5 candidate",
            "",
            "这些决策只更新审核状态，不代表实现、发布或执行。",
        ]
    )
    return "\n".join(lines)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def _append_audit(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "created_at": utc_now(),
        "request_id": "evolution-ledger-001",
        "event_type": "candidate_user_decision_applied",
        "actor": "codex",
        "payload": payload,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def _adoption_boundary_note() -> str:
    return (
        "进入候选 != 已采用；进入 backlog != 已实现；生成 proposal != 已批准；"
        "写入 task_plan != 已执行；执行完成 != 已 release。"
    )


def render_ledger_markdown(ledger: dict[str, Any]) -> str:
    lines = [
        "# Control Layer Evolution Ledger",
        "",
        f"- ledger_id: `{ledger.get('ledger_id')}`",
        f"- version: `{ledger.get('version')}`",
        f"- generated_at: `{ledger.get('generated_at')}`",
        f"- entry_count: `{len(ledger.get('entries', []))}`",
        "",
        "## Traceability Model",
        "",
        "```text",
        "Daily Research -> Artifact -> Codex Evaluation -> Backlog Candidate -> Architecture Backlog",
        "Architecture Backlog -> Proposal -> User Approval -> Draft Task Plan -> Executable Task Plan",
        "Executable Task Plan -> Implementation -> Checkpoint/Audit -> Tests -> Release Snapshot",
        "```",
        "",
        "## Entries",
        "",
    ]
    for entry in ledger.get("entries", []):
        lines.extend(
            [
                f"### {entry.get('entry_id')}",
                "",
                f"- title: {entry.get('title')}",
                f"- source_type: `{entry.get('source_type')}`",
                f"- source_ref: `{entry.get('source_ref')}`",
                f"- status: `{entry.get('status')}`",
                f"- decision: `{entry.get('decision')}`",
                f"- user_decision: `{entry.get('user_decision')}`",
                f"- risk_level: `{entry.get('risk_level')}`",
                f"- evidence_level: `{entry.get('evidence_level')}`",
                f"- parent_entry_ids: `{entry.get('parent_entry_ids')}`",
                f"- child_entry_ids: `{entry.get('child_entry_ids')}`",
                f"- orphan: `{entry.get('orphan')}`",
                "",
                str(entry.get("summary", "")),
                "",
            ]
        )
    missing = ledger.get("missing_sources") or []
    if missing:
        lines.extend(["## Missing Sources", ""])
        lines.extend(f"- `{source}`" for source in missing)
        lines.append("")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build and validate the control-layer evolution ledger.")
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR))
    parser.add_argument("--backlog", default="runs/pro_agents/architecture_backlog.jsonl")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("validate")
    review = sub.add_parser("review-candidates")
    review.add_argument("--decisions-json", default="")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    builder = EvolutionLedgerBuilder(run_dir=Path(args.run_dir), backlog_path=Path(args.backlog))
    if args.command == "build":
        print(json.dumps(builder.write_reports(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(builder.validate(), ensure_ascii=False, indent=2))
        return
    if args.command == "review-candidates":
        decisions = DEFAULT_CANDIDATE_DECISIONS
        if args.decisions_json:
            decisions = json.loads(args.decisions_json)
        print(json.dumps(apply_user_candidate_decisions(run_dir=Path(args.run_dir), decisions=decisions), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
