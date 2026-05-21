from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

from orchestrator.architecture_backlog import ArchitectureBacklogStore
from orchestrator.audit import AuditLogger
from orchestrator.proposals import create_codex_evaluation, create_research_artifact

DailyResearchMode = Literal["dry_run", "fixture", "real_tool_request", "real_tool"]
SUPPORTED_DAILY_RESEARCH_MODES: tuple[str, ...] = (
    "dry_run",
    "fixture",
    "real_tool_request",
    "real_tool",
)


def select_github_tool_for_research_goal(goal: str) -> dict[str, str]:
    """Select a non-deprecated GitHub source for daily research planning only."""
    normalized = goal.lower()
    if any(term in normalized for term in ("public", "open source", "公开", "开源", "search")):
        return {
            "source_id": "github_public_search",
            "reason": "goal asks for public project discovery",
            "fallback": "web_search_request_requires_approval",
            "auto_switch": "deny",
        }
    if any(term in normalized for term in ("repo", "repository", "authorized", "授权", "仓库")):
        return {
            "source_id": "github_repo_read",
            "reason": "goal asks for authorized repository reading",
            "fallback": "ask_user_to_confirm_repo_scope",
            "auto_switch": "deny",
        }
    return {
        "source_id": "needs_user_input",
        "reason": "cannot infer public search versus repo read",
        "fallback": "ask_user",
        "auto_switch": "deny",
    }


@dataclass(frozen=True)
class DailyResearchJob:
    job_id: str
    agent_id: str
    title: str
    purpose: str
    output_kind: Literal["architecture_upgrade", "learning_material"]


DAILY_RESEARCH_JOBS: dict[str, DailyResearchJob] = {
    "architecture_self_upgrade_daily": DailyResearchJob(
        job_id="architecture_self_upgrade_daily",
        agent_id="architecture_self_upgrade_scout",
        title="Daily architecture self-upgrade research",
        purpose=(
            "Collect control-layer improvement signals for artifact review, "
            "Codex evaluation, architecture backlog, permission, checkpoint, "
            "audit, registry, and workbench review flows."
        ),
        output_kind="architecture_upgrade",
    ),
    "ai_breakthrough_daily": DailyResearchJob(
        job_id="ai_breakthrough_daily",
        agent_id="ai_breakthrough_scout",
        title="Daily AI breakthrough learning research",
        purpose=(
            "Collect AI technique learning material for study artifacts. "
            "Learning material must not become implementation work without "
            "Codex evaluation, proposal review, and user approval."
        ),
        output_kind="learning_material",
    ),
}

DAILY_RESEARCH_REAL_TOOL_TEMPLATES: dict[str, dict[str, Any]] = {
    "architecture_self_upgrade_daily": {
        "default_mode": "real_tool_request",
        "default_tool_source": "web_search",
        "query_theme": (
            "AI coding agent control plane / agent workflow governance / "
            "approval / audit / checkpoint / tool permission / registry"
        ),
        "max_queries_per_day": 1,
        "max_results_per_query": 10,
        "can_run_real_tool_without_per_run_approval": False,
        "forbidden_actions": [
            "modify_code",
            "generate_executable_task_plan",
            "call_executor",
            "enable_tool",
            "enable_skill",
            "enable_executor",
            "write_business_repo",
        ],
    }
}


class DailyResearchRunner:
    def __init__(
        self,
        *,
        output_root: str | Path = "runs/daily_research",
        backlog_path: str | Path = "runs/pro_agents/architecture_backlog.jsonl",
        mode: DailyResearchMode = "dry_run",
        real_tool_approved: bool = False,
    ) -> None:
        self.output_root = Path(output_root)
        self.backlog = ArchitectureBacklogStore(Path(backlog_path))
        self.mode = mode
        self.real_tool_approved = real_tool_approved

    def list_jobs(self) -> list[dict[str, str]]:
        return [
            {
                "job_id": job.job_id,
                "agent_id": job.agent_id,
                "title": job.title,
                "purpose": job.purpose,
                "output_kind": job.output_kind,
            }
            for job in DAILY_RESEARCH_JOBS.values()
        ]

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        if self.mode not in SUPPORTED_DAILY_RESEARCH_MODES:
            errors.append(f"unsupported mode: {self.mode}")
        for job_id, job in DAILY_RESEARCH_JOBS.items():
            if not job.job_id or job.job_id != job_id:
                errors.append(f"{job_id}: job_id mismatch")
            if job.output_kind not in {"architecture_upgrade", "learning_material"}:
                errors.append(f"{job_id}: unsupported output_kind")
        return {
            "ok": not errors,
            "mode": self.mode,
            "job_count": len(DAILY_RESEARCH_JOBS),
            "jobs": [job.job_id for job in DAILY_RESEARCH_JOBS.values()],
            "errors": errors,
        }

    def validate_real_tool_gate(self) -> dict[str, Any]:
        errors: list[str] = []
        if self.mode == "real_tool" and not self.real_tool_approved:
            errors.append("real_tool mode requires explicit user approval before execution")
        return {
            "ok": not errors,
            "supported_modes": list(SUPPORTED_DAILY_RESEARCH_MODES),
            "default_mode": "dry_run",
            "current_mode": self.mode,
            "real_tool_requires_user_approval": True,
            "real_tool_approved": self.real_tool_approved,
            "dry_run_evidence_level": "low",
            "dry_run_requires_real_tool_run": True,
            "fixture_requires_real_tool_run": True,
            "real_tool_request_executes_network": False,
            "artifact_direct_to_task_plan": "deny",
            "errors": errors,
        }

    def run_all(self, *, run_date: str | None = None) -> list[dict[str, Any]]:
        return [self.run(job_id, run_date=run_date) for job_id in DAILY_RESEARCH_JOBS]

    def run(self, job_id: str, *, run_date: str | None = None) -> dict[str, Any]:
        if job_id not in DAILY_RESEARCH_JOBS:
            raise KeyError(f"unknown daily research job: {job_id}")
        if self.mode == "real_tool" and not self.real_tool_approved:
            raise PermissionError("real_tool mode requires explicit user approval")

        job = DAILY_RESEARCH_JOBS[job_id]
        day = run_date or date.today().isoformat()
        run_dir = self.output_root / day / job.job_id
        run_dir.mkdir(parents=True, exist_ok=True)
        audit = AuditLogger(run_dir / "audit.jsonl")

        artifact = self._build_artifact(job, day)
        evaluation = self._build_evaluation(artifact, job)
        backlog_candidate = self.backlog.add_from_artifact(
            {
                "artifact_id": artifact["artifact_id"],
                "agent_id": artifact["agent_id"],
                "title": artifact["title"],
                "content": artifact["content"],
            },
            project_id="control_layer" if job.output_kind == "architecture_upgrade" else "learning_material",
        )

        self._write_json(run_dir / "artifact.json", artifact)
        (run_dir / "artifact.md").write_text(self._render_artifact_md(artifact, job), encoding="utf-8")
        self._write_json(run_dir / "codex_evaluation.json", evaluation)
        self._write_json(run_dir / "backlog_candidate.json", backlog_candidate)
        audit.record(
            request_id=f"daily-research-{day}",
            event_type="daily_research_run",
            actor="orchestrator.daily_research",
            payload={
                "job_id": job.job_id,
                "mode": self.mode,
                "artifact_id": artifact["artifact_id"],
                "backlog_id": backlog_candidate["backlog_id"],
                "network_executed": artifact["network_executed"],
                "writes": [
                    "artifact.json",
                    "artifact.md",
                    "codex_evaluation.json",
                    "backlog_candidate.json",
                    "audit.jsonl",
                ],
            },
        )
        return {
            "ok": True,
            "job_id": job.job_id,
            "mode": self.mode,
            "run_dir": str(run_dir),
            "artifact_id": artifact["artifact_id"],
            "backlog_id": backlog_candidate["backlog_id"],
            "backlog_status": backlog_candidate["status"],
            "requires_real_tool_run": artifact["requires_real_tool_run"],
            "network_executed": artifact["network_executed"],
        }

    def _build_artifact(self, job: DailyResearchJob, day: str) -> dict[str, Any]:
        mode_profile = _mode_profile(self.mode, self.real_tool_approved)
        content = (
            f"{job.title}\n\n"
            f"Mode: {self.mode}\n"
            f"Purpose: {job.purpose}\n\n"
            "Facts:\n"
            f"- This artifact was produced by the daily research control-layer job {job.job_id}.\n"
            f"- Network executed: {mode_profile['network_executed']}.\n"
            f"- Evidence level: {mode_profile['evidence_level']}.\n\n"
            "Inferences:\n"
            "- The output can be reviewed and triaged, but cannot directly become an executable task_plan.\n\n"
            "Recommendations:\n"
            "- Route through artifact review, Codex evaluation, backlog proposal, user approval, then draft task_plan.\n"
        )
        artifact = create_research_artifact(
            artifact_id=f"{job.agent_id}-{day}-{self.mode}",
            agent_id=job.agent_id,
            title=job.title,
            content=content,
            source_summary=mode_profile["source_summary"],
            evidence_level=mode_profile["evidence_level"],
            source_urls=mode_profile["source_urls"],
        )
        artifact.update(
            {
                "mode": self.mode,
                "requires_real_tool_run": mode_profile["requires_real_tool_run"],
                "network_executed": mode_profile["network_executed"],
                "facts": [
                    "daily research artifact generated",
                    f"mode={self.mode}",
                    f"evidence_level={mode_profile['evidence_level']}",
                ],
                "inferences": [job.purpose],
                "recommendations": [
                    "send to artifact review",
                    "run Codex evaluation before backlog proposal",
                    "require user approval before any task_plan",
                ],
            }
        )
        return artifact

    def _build_evaluation(self, artifact: dict[str, Any], job: DailyResearchJob) -> dict[str, Any]:
        evidence_gaps = _evidence_gaps_for_mode(self.mode)
        if job.output_kind == "learning_material":
            return create_codex_evaluation(
                source_artifact_id=str(artifact["artifact_id"]),
                decision="learning_only",
                rationale="AI breakthrough daily is learning material by default and should not enter implementation.",
                risks=[],
                risk_level="low",
                fits_control_layer=True,
                requires_user_approval=False,
                evidence_gaps=evidence_gaps,
                recommended_next_action="learning_archive",
            )
        return create_codex_evaluation(
            source_artifact_id=str(artifact["artifact_id"]),
            decision="candidate",
            rationale="Architecture self-upgrade research may enter backlog review, but not execution.",
            risks=["may affect permissions, tools, executors, or approval flow"],
            risk_level="medium",
            fits_control_layer=True,
            requires_user_approval=True,
            evidence_gaps=evidence_gaps,
            recommended_next_action="create_backlog",
        )

    def _render_artifact_md(self, artifact: dict[str, Any], job: DailyResearchJob) -> str:
        return (
            f"# {artifact['title']}\n\n"
            f"- job_id: {job.job_id}\n"
            f"- agent_id: {job.agent_id}\n"
            f"- mode: {artifact['mode']}\n"
            f"- evidence_level: {artifact['evidence_level']}\n"
            f"- requires_real_tool_run: {artifact['requires_real_tool_run']}\n"
            f"- network_executed: {artifact['network_executed']}\n\n"
            "## Content\n\n"
            f"{artifact['content']}\n\n"
            "## Boundary\n\n"
            "- Daily research can create artifact, evaluation, and backlog candidate only.\n"
            "- It cannot directly create executable task_plan or call executor.\n"
        )

    def _write_json(self, path: Path, payload: dict[str, Any]) -> None:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _mode_profile(mode: str, real_tool_approved: bool) -> dict[str, Any]:
    if mode == "fixture":
        return {
            "source_summary": "local fixture source; no network source was queried",
            "evidence_level": "medium",
            "source_urls": [],
            "requires_real_tool_run": True,
            "network_executed": False,
        }
    if mode == "real_tool_request":
        return {
            "source_summary": "real tool request generated; network execution requires user approval",
            "evidence_level": "low",
            "source_urls": [],
            "requires_real_tool_run": True,
            "network_executed": False,
        }
    if mode == "real_tool" and real_tool_approved:
        return {
            "source_summary": "real tool mode was approved by user; host tool execution is required for high evidence",
            "evidence_level": "medium",
            "source_urls": [],
            "requires_real_tool_run": True,
            "network_executed": False,
        }
    return {
        "source_summary": "dry-run placeholder; no network source was queried",
        "evidence_level": "low",
        "source_urls": [],
        "requires_real_tool_run": True,
        "network_executed": False,
    }


def _evidence_gaps_for_mode(mode: str) -> list[str]:
    if mode == "fixture":
        return ["fixture mode uses local samples and still requires real source retrieval"]
    if mode == "real_tool_request":
        return ["real tool request has not been executed yet"]
    if mode == "real_tool":
        return ["real tool execution must provide source URLs before high-confidence claims"]
    return ["dry_run mode; real source retrieval is still required"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run daily research artifact/evaluation/backlog jobs.")
    parser.add_argument("--output-root", default="runs/daily_research")
    parser.add_argument("--backlog", default="runs/pro_agents/architecture_backlog.jsonl")
    parser.add_argument("--mode", choices=list(SUPPORTED_DAILY_RESEARCH_MODES), default="dry_run")
    parser.add_argument("--real-tool-approved", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run")
    run.add_argument("--job", required=True, choices=sorted(DAILY_RESEARCH_JOBS))
    run.add_argument("--date", default="")
    run.add_argument("--mode", dest="command_mode", choices=list(SUPPORTED_DAILY_RESEARCH_MODES))

    run_all = sub.add_parser("run-all")
    run_all.add_argument("--date", default="")
    run_all.add_argument("--mode", dest="command_mode", choices=list(SUPPORTED_DAILY_RESEARCH_MODES))

    sub.add_parser("list")
    sub.add_parser("validate")
    gate = sub.add_parser("validate-real-tool-gate")
    gate.add_argument("--mode", dest="command_mode", choices=list(SUPPORTED_DAILY_RESEARCH_MODES))
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    mode = getattr(args, "command_mode", None) or args.mode
    runner = DailyResearchRunner(
        output_root=args.output_root,
        backlog_path=args.backlog,
        mode=mode,
        real_tool_approved=args.real_tool_approved,
    )
    if args.command == "list":
        print(json.dumps(runner.list_jobs(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(runner.validate(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate-real-tool-gate":
        print(json.dumps(runner.validate_real_tool_gate(), ensure_ascii=False, indent=2))
        return
    if args.command == "run":
        print(json.dumps(runner.run(args.job, run_date=args.date or None), ensure_ascii=False, indent=2))
        return
    if args.command == "run-all":
        print(json.dumps(runner.run_all(run_date=args.date or None), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
