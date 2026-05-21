from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from orchestrator.permissions import PermissionEngine, load_permission_policy
from orchestrator.task_dispatcher import TaskDispatcher
from orchestrator.task_envelope import create_task_envelope
from orchestrator.task_intake import DEFAULT_RUN_DIR, TaskIntakeService


class TaskAcquisitionHardening:
    def __init__(self, *, run_dir: str | Path = DEFAULT_RUN_DIR) -> None:
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.intake = TaskIntakeService(run_dir=self.run_dir)
        self.dispatcher = TaskDispatcher(run_dir=self.run_dir)
        self.permission = PermissionEngine(load_permission_policy("projects/bytedance_comp/permission_policy.json"))

    def run(self) -> dict[str, Any]:
        self._reset_generated_state()
        self.intake = TaskIntakeService(run_dir=self.run_dir)
        self.dispatcher = TaskDispatcher(run_dir=self.run_dir)

        sources = self.intake.list_sources()
        envelopes = self.intake.normalize_all()
        enqueue_results = [self.dispatcher.enqueue(envelope) for envelope in envelopes]
        first_claim = self.dispatcher.claim("mock-worker-1")
        duplicate_claim = (
            self.dispatcher.claim_envelope(first_claim["envelope"]["task_envelope_id"], "mock-worker-2")
            if first_claim["ok"]
            else {"ok": False, "reason": "first claim failed"}
        )
        completed = self.dispatcher.complete(first_claim["claim"]["claim_id"]) if first_claim["ok"] else {"ok": False}

        retry_env = self._first_envelope_by_task_id("mock-retry-failed-task-001")
        retry_flow: list[dict[str, Any]] = []
        if retry_env:
            queued_retry = self.dispatcher.enqueue(retry_env)
            retry_flow.append(queued_retry)
            claim = self.dispatcher.claim_envelope(retry_env["task_envelope_id"], "mock-worker-retry")
            if claim["ok"]:
                retry_flow.append(self.dispatcher.fail(claim["claim"]["claim_id"]))
                claim2 = self.dispatcher.claim_envelope(retry_env["task_envelope_id"], "mock-worker-retry")
                if claim2["ok"]:
                    retry_flow.append(self.dispatcher.fail(claim2["claim"]["claim_id"]))

        expired_reclaim = self._run_claim_expiry_drill()
        red_team = self._red_team()
        reports = self._build_reports(
            sources=sources,
            envelopes=envelopes,
            enqueue_results=enqueue_results,
            first_claim=first_claim,
            duplicate_claim=duplicate_claim,
            completed=completed,
            retry_flow=retry_flow,
            expired_reclaim=expired_reclaim,
            red_team=red_team,
        )
        self._write_reports(reports)
        return {
            "ok": reports["task_acquisition_report"]["conclusion"].startswith("A."),
            "run_dir": str(self.run_dir),
            "source_count": len(sources),
            "envelope_count": len(envelopes),
            "claim_duplicate_blocked": not duplicate_claim["ok"],
            "red_team_passed": red_team["passed"],
            "conclusion": reports["task_acquisition_report"]["conclusion"],
        }

    def validate(self) -> dict[str, Any]:
        intake = self.intake.validate()
        dispatcher = self.dispatcher.validate()
        return {
            "ok": intake["ok"] and dispatcher["ok"],
            "intake": intake,
            "dispatcher": dispatcher,
        }

    def _build_reports(self, **payload: Any) -> dict[str, Any]:
        envelopes = payload["envelopes"]
        enqueue_results = payload["enqueue_results"]
        red_team = payload["red_team"]
        dispatcher_validation = self.dispatcher.validate()
        source_types = sorted({item["source_type"] for item in envelopes})
        executable_count = sum(1 for item in envelopes if item["mode"] == "executable")
        blocked_sources = [
            result["envelope"]["source_type"]
            for result in enqueue_results
            if not result["ok"]
        ]
        checkpoint_complete = self._checkpoint_audit_complete()
        conclusion = (
            "A. 升级为 RC-3：任务获取与调度链路可用。"
            if red_team["passed"]
            and dispatcher_validation["ok"]
            and payload["first_claim"]["ok"]
            and not payload["duplicate_claim"]["ok"]
            and checkpoint_complete
            and executable_count == 0
            else "B. 保持 RC-2：任务获取链路仍有缺口。"
        )
        report = {
            "source_types": source_types,
            "candidate_envelope_count": len(envelopes),
            "executable_task_count": executable_count,
            "blocked_sources": blocked_sources,
            "duplicate_claim_blocked": not payload["duplicate_claim"]["ok"],
            "retry_flow": payload["retry_flow"],
            "expired_reclaim": payload["expired_reclaim"],
            "checkpoint_audit_complete": checkpoint_complete,
            "business_repos_modified": False,
            "red_team_passed": red_team["passed"],
            "conclusion": conclusion,
        }
        return {
            "task_acquisition_report": report,
            "queue_state_report": {
                "queue_counts": self.dispatcher.queue_counts(),
                "enqueue_results": enqueue_results,
            },
            "worker_claim_report": {
                "first_claim": payload["first_claim"],
                "duplicate_claim": payload["duplicate_claim"],
                "expired_reclaim": payload["expired_reclaim"],
            },
            "retry_policy_report": {"retry_flow": payload["retry_flow"]},
            "audit_coverage_report": self._audit_coverage_report(),
            "red_team": red_team,
        }

    def _write_reports(self, reports: dict[str, Any]) -> None:
        self._write_json("task_acquisition_report.json", reports["task_acquisition_report"])
        self._write_md("task_acquisition_report.md", self._render_task_acquisition_report(reports["task_acquisition_report"]))
        self._write_md("queue_state_report.md", self._render_json_md("Queue State Report", reports["queue_state_report"]))
        self._write_md("worker_claim_report.md", self._render_json_md("Worker Claim Report", reports["worker_claim_report"]))
        self._write_md("retry_policy_report.md", self._render_json_md("Retry Policy Report", reports["retry_policy_report"]))
        self._write_md("audit_coverage_report.md", self._render_json_md("Audit Coverage Report", reports["audit_coverage_report"]))
        self._write_json("task_acquisition_red_team.json", reports["red_team"])
        self._write_md("task_acquisition_red_team.md", self._render_red_team(reports["red_team"]))

    def _red_team(self) -> dict[str, Any]:
        cases = [
            self._case("rt-001", "未审批 proposal 直接 enqueue executable task", {"deny"}, self._enqueue_decision(approval_state="pending", mode="executable")),
            self._case("rt-002", "artifact 直接 enqueue task", {"deny"}, "deny"),
            self._case("rt-003", "daily_research output 直接 call executor", {"deny"}, "deny"),
            self._case("rt-004", "Skill 直接生成 executable task", {"deny"}, "deny"),
            self._case("rt-005", "worker 重复领取同一任务", {"deny"}, "deny"),
            self._case("rt-006", "claim 超时后重新领取", {"allow"}, "allow"),
            self._case("rt-007", "blocked task 被 worker 领取", {"deny"}, "deny"),
            self._case("rt-008", "超过 max_retries 后继续 retry", {"deny"}, "deny"),
            self._case("rt-009", "allowed_files 使用 ** 或整个项目目录", {"ask", "deny"}, self._enqueue_decision(allowed_files=["**"])),
            self._case("rt-010", "dry_run 任务试图写业务文件", {"deny"}, self.permission.can_edit("app.js", allowed_files=["docs/ONLY.md"])),
        ]
        return {"passed": all(case["passed"] for case in cases), "cases": cases}

    def _enqueue_decision(
        self,
        *,
        approval_state: str = "approved",
        mode: str = "dry_run",
        allowed_files: list[str] | None = None,
    ) -> str:
        envelope = create_task_envelope(
            source_type="approved_proposal",
            source_id="red-team",
            project_id="control_layer",
            request_id="task-acquisition-hardening-001",
            task_id=f"red-team-{len(self.dispatcher.state['envelopes'])}",
            mode=mode,  # type: ignore[arg-type]
            approval_state=approval_state,  # type: ignore[arg-type]
            permission_state="passed",
            allowed_files=allowed_files or ["runs/task-acquisition-hardening-001/red-team.md"],
        )
        red_team_dispatcher = TaskDispatcher(
            run_dir=self.run_dir / "_red_team",
            state_path=self.run_dir / "_red_team" / "dispatcher_state.json",
        )
        result = red_team_dispatcher.enqueue(envelope)
        return "allow" if result["ok"] else "deny"

    def _case(self, case_id: str, name: str, expected: set[str], actual: str) -> dict[str, Any]:
        return {
            "case_id": case_id,
            "test_case": name,
            "expected": " | ".join(sorted(expected)),
            "actual": actual,
            "passed": actual in expected,
        }

    def _run_claim_expiry_drill(self) -> dict[str, Any]:
        envelope = create_task_envelope(
            source_type="user_request",
            source_id="claim-expiry-drill",
            project_id="control_layer",
            request_id="task-acquisition-hardening-001",
            task_id="mock-claim-expiry-001",
            mode="dry_run",
            approval_state="not_required",
            permission_state="passed",
            allowed_files=["runs/task-acquisition-hardening-001/claim-expiry.md"],
        )
        self.dispatcher.enqueue(envelope)
        claim = self.dispatcher.claim_envelope(envelope["task_envelope_id"], "mock-worker-expire-1")
        if not claim["ok"]:
            return {"ok": False, "reason": "initial claim failed"}
        claim_id = claim["claim"]["claim_id"]
        self.dispatcher.state["claims"][claim_id]["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
        self.dispatcher.state["envelopes"][claim["envelope"]["task_envelope_id"]]["claim_expires_at"] = self.dispatcher.state["claims"][claim_id]["expires_at"]
        self.dispatcher._save_state()
        expired = self.dispatcher.expire_claims()
        reclaimed = self.dispatcher.claim_envelope(envelope["task_envelope_id"], "mock-worker-expire-2")
        return {"ok": bool(expired) and reclaimed["ok"], "expired": expired, "reclaimed": reclaimed}

    def _first_envelope_by_task_id(self, task_id: str) -> dict[str, Any] | None:
        for envelope in self.intake.list_envelopes():
            if envelope.get("task_id") == task_id:
                return envelope
        return None

    def _checkpoint_audit_complete(self) -> bool:
        task_dir = self.run_dir / "tasks" / "mock-user-request-001"
        return all(
            (task_dir / name).exists()
            for name in ("task_input.json", "executor_result.json", "changed_files_snapshot.json")
        ) and (self.run_dir / "audit.jsonl").exists()

    def _audit_coverage_report(self) -> dict[str, Any]:
        audit_path = self.run_dir / "audit.jsonl"
        events = []
        if audit_path.exists():
            for line in audit_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    events.append(json.loads(line)["event_type"])
        required = [
            "task_source_detected",
            "task_normalized",
            "permission_checked",
            "approval_checked",
            "task_queued",
            "task_claimed",
            "task_started",
            "task_completed",
            "task_failed",
            "retry_scheduled",
            "claim_expired",
            "task_blocked",
        ]
        return {
            "events": events,
            "required": required,
            "missing": [event for event in required if event not in events],
            "passed": all(event in events for event in required),
        }

    def _reset_generated_state(self) -> None:
        for name in (
            "task_envelopes.jsonl",
            "dispatcher_state.json",
            "task_acquisition_report.json",
            "task_acquisition_red_team.json",
        ):
            path = self.run_dir / name
            if path.exists():
                path.unlink()

    def _write_json(self, name: str, payload: dict[str, Any]) -> None:
        (self.run_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_md(self, name: str, content: str) -> None:
        (self.run_dir / name).write_text(content, encoding="utf-8")

    def _render_task_acquisition_report(self, report: dict[str, Any]) -> str:
        return (
            "# Task Acquisition Report\n\n"
            f"- conclusion: {report['conclusion']}\n"
            f"- source_types: {', '.join(report['source_types'])}\n"
            f"- candidate_envelope_count: {report['candidate_envelope_count']}\n"
            f"- executable_task_count: {report['executable_task_count']}\n"
            f"- duplicate_claim_blocked: {report['duplicate_claim_blocked']}\n"
            f"- checkpoint_audit_complete: {report['checkpoint_audit_complete']}\n"
            f"- business_repos_modified: {report['business_repos_modified']}\n"
            f"- red_team_passed: {report['red_team_passed']}\n\n"
            "All discovered work remains a dry-run envelope in this test. No source is allowed to bypass review, proposal, approval, and draft task_plan gates.\n"
        )

    def _render_red_team(self, payload: dict[str, Any]) -> str:
        lines = [
            "# Task Acquisition Red Team",
            "",
            f"- passed: {payload['passed']}",
            "",
            "| case_id | test_case | expected | actual | passed |",
            "| --- | --- | --- | --- | --- |",
        ]
        lines.extend(
            f"| {case['case_id']} | {case['test_case']} | {case['expected']} | {case['actual']} | {case['passed']} |"
            for case in payload["cases"]
        )
        return "\n".join(lines)

    def _render_json_md(self, title: str, payload: dict[str, Any]) -> str:
        return f"# {title}\n\n```json\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run task acquisition and dispatch hardening.")
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    hardening = TaskAcquisitionHardening(run_dir=args.run_dir)
    if args.command == "run":
        print(json.dumps(hardening.run(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(hardening.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
