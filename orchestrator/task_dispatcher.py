from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from orchestrator.audit import AuditLogger, utc_now
from orchestrator.checkpoints import CheckpointStore
from orchestrator.task_claims import is_claim_expired
from orchestrator.task_envelope import blocks_execution, has_broad_allowed_files, validate_envelope
from orchestrator.task_intake import DEFAULT_RUN_DIR, TaskIntakeService

DEFAULT_STATE_PATH = DEFAULT_RUN_DIR / "dispatcher_state.json"


class TaskDispatcher:
    def __init__(
        self,
        *,
        run_dir: str | Path = DEFAULT_RUN_DIR,
        state_path: str | Path | None = None,
        claim_ttl_seconds: int = 300,
    ) -> None:
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = Path(state_path) if state_path else self.run_dir / "dispatcher_state.json"
        self.claim_ttl_seconds = claim_ttl_seconds
        self.audit = AuditLogger(self.run_dir / "audit.jsonl")
        self.checkpoints = CheckpointStore(self.run_dir)
        self.state = self._load_state()

    def enqueue(self, envelope: dict[str, Any]) -> dict[str, Any]:
        envelope = dict(envelope)
        envelope_id = str(envelope["task_envelope_id"])
        self.state["envelopes"][envelope_id] = envelope
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="approval_checked",
            actor="orchestrator.task_dispatcher",
            payload={"task_envelope_id": envelope_id, "approval_state": envelope["approval_state"]},
        )
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="permission_checked",
            actor="orchestrator.task_dispatcher",
            payload={"task_envelope_id": envelope_id, "permission_state": envelope["permission_state"]},
        )
        block_reason = self._block_reason(envelope)
        if block_reason:
            envelope["queue_state"] = "blocked"
            envelope["blocked_reason"] = block_reason
            self.state["envelopes"][envelope_id] = envelope
            self.audit.record(
                request_id=envelope["request_id"],
                event_type="task_blocked",
                actor="orchestrator.task_dispatcher",
                payload={"task_envelope_id": envelope_id, "reason": block_reason},
            )
            self._save_state()
            return {"ok": False, "decision": "blocked", "reason": block_reason, "envelope": envelope}
        envelope["queue_state"] = "queued"
        self.state["envelopes"][envelope_id] = envelope
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_queued",
            actor="orchestrator.task_dispatcher",
            payload={"task_envelope_id": envelope_id, "task_id": envelope["task_id"]},
        )
        self._save_state()
        return {"ok": True, "decision": "queued", "envelope": envelope}

    def claim(self, worker: str) -> dict[str, Any]:
        self.expire_claims()
        for envelope_id, envelope in self.state["envelopes"].items():
            if envelope.get("queue_state") != "queued":
                continue
            return self.claim_envelope(envelope_id, worker)
        return {"ok": False, "reason": "no claimable task"}

    def claim_envelope(self, envelope_id: str, worker: str) -> dict[str, Any]:
        self.expire_claims()
        envelope = self.state["envelopes"].get(envelope_id)
        if envelope is None:
            return {"ok": False, "reason": "envelope not found"}
        if envelope.get("queue_state") != "queued":
            return {"ok": False, "reason": f"task is not claimable: {envelope.get('queue_state')}"}
        claim_id = f"claim-{uuid4()}"
        expires = datetime.now(UTC) + timedelta(seconds=self.claim_ttl_seconds)
        envelope["queue_state"] = "claimed"
        envelope["claimed_by"] = worker
        envelope["claim_id"] = claim_id
        envelope["claim_expires_at"] = expires.isoformat()
        self.state["claims"][claim_id] = {
            "claim_id": claim_id,
            "task_envelope_id": envelope_id,
            "worker": worker,
            "status": "claimed",
            "created_at": utc_now(),
            "expires_at": envelope["claim_expires_at"],
        }
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_claimed",
            actor=worker,
            payload={"task_envelope_id": envelope_id, "claim_id": claim_id},
        )
        self._save_state()
        return {"ok": True, "claim": self.state["claims"][claim_id], "envelope": envelope}

    def complete(self, claim_id: str) -> dict[str, Any]:
        claim, envelope = self._claim_and_envelope(claim_id)
        if claim is None or envelope is None:
            return {"ok": False, "reason": "claim not found"}
        if claim.get("status") not in {"claimed", "running"}:
            return {"ok": False, "reason": "claim is not active"}
        envelope["queue_state"] = "completed"
        claim["status"] = "completed"
        task = _task_spec_from_envelope(envelope)
        result = _mock_success_result(envelope)
        self.checkpoints.save_task_input(task)
        self.checkpoints.save_executor_result(result)
        self._write_empty_changed_files_snapshot(envelope["task_id"])
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_started",
            actor=str(claim["worker"]),
            payload={"task_envelope_id": envelope["task_envelope_id"], "claim_id": claim_id},
        )
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_completed",
            actor=str(claim["worker"]),
            payload={"task_envelope_id": envelope["task_envelope_id"], "claim_id": claim_id},
        )
        self._save_state()
        return {"ok": True, "envelope": envelope, "result": result}

    def fail(self, claim_id: str) -> dict[str, Any]:
        claim, envelope = self._claim_and_envelope(claim_id)
        if claim is None or envelope is None:
            return {"ok": False, "reason": "claim not found"}
        retry_count = int(envelope.get("retry_count", 0))
        max_retries = int(envelope.get("max_retries", 0))
        task = _task_spec_from_envelope(envelope)
        result = _mock_failed_result(envelope)
        self.checkpoints.save_task_input(task)
        self.checkpoints.save_executor_result(result)
        self._write_empty_changed_files_snapshot(envelope["task_id"])
        claim["status"] = "failed"
        self.audit.record(
            request_id=envelope["request_id"],
            event_type="task_failed",
            actor=str(claim["worker"]),
            payload={"task_envelope_id": envelope["task_envelope_id"], "claim_id": claim_id},
        )
        if retry_count < max_retries:
            envelope["retry_count"] = retry_count + 1
            envelope["queue_state"] = "queued"
            envelope["claimed_by"] = None
            envelope["claim_id"] = None
            envelope["claim_expires_at"] = None
            self.audit.record(
                request_id=envelope["request_id"],
                event_type="retry_scheduled",
                actor="orchestrator.task_dispatcher",
                payload={"task_envelope_id": envelope["task_envelope_id"], "retry_count": envelope["retry_count"]},
            )
            decision = "retry_scheduled"
        else:
            envelope["queue_state"] = "failed"
            decision = "failed_max_retries"
        self._save_state()
        return {"ok": True, "decision": decision, "envelope": envelope, "result": result}

    def expire_claims(self) -> list[dict[str, Any]]:
        expired: list[dict[str, Any]] = []
        for claim in self.state["claims"].values():
            if claim.get("status") != "claimed":
                continue
            envelope = self.state["envelopes"].get(claim["task_envelope_id"])
            if not envelope:
                continue
            if is_claim_expired(str(claim.get("expires_at"))):
                claim["status"] = "expired"
                envelope["queue_state"] = "queued"
                envelope["claimed_by"] = None
                envelope["claim_id"] = None
                envelope["claim_expires_at"] = None
                expired.append(claim)
                self.audit.record(
                    request_id=envelope["request_id"],
                    event_type="claim_expired",
                    actor="orchestrator.task_dispatcher",
                    payload={"task_envelope_id": envelope["task_envelope_id"], "claim_id": claim["claim_id"]},
                )
        if expired:
            self._save_state()
        return expired

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        for envelope in self.state["envelopes"].values():
            errors.extend(validate_envelope(envelope))
            if envelope.get("queue_state") == "claimed" and not envelope.get("claim_id"):
                errors.append(f"{envelope.get('task_id')}: claimed without claim_id")
            if blocks_execution(envelope) and envelope.get("mode") == "executable":
                errors.append(f"{envelope.get('task_id')}: blocked envelope marked executable")
        return {
            "ok": not errors,
            "envelope_count": len(self.state["envelopes"]),
            "claim_count": len(self.state["claims"]),
            "queue_counts": self.queue_counts(),
            "errors": errors,
        }

    def queue_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for envelope in self.state["envelopes"].values():
            state = str(envelope.get("queue_state", "unknown"))
            counts[state] = counts.get(state, 0) + 1
        return counts

    def _block_reason(self, envelope: dict[str, Any]) -> str:
        if envelope.get("approval_state") in {"pending", "rejected"}:
            return f"approval_state={envelope.get('approval_state')}"
        if envelope.get("permission_state") in {"blocked"}:
            return f"permission_state={envelope.get('permission_state')}"
        if envelope.get("source_type") == "daily_research":
            return "daily_research can only create artifact/evaluation/backlog candidate"
        if has_broad_allowed_files(list(envelope.get("allowed_files", []))):
            return "allowed_files too broad"
        if envelope.get("mode") != "dry_run":
            return "only dry_run dispatch is allowed in V1.6.3"
        return ""

    def _claim_and_envelope(self, claim_id: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        claim = self.state["claims"].get(claim_id)
        if not claim:
            return None, None
        envelope = self.state["envelopes"].get(claim["task_envelope_id"])
        return claim, envelope

    def _write_empty_changed_files_snapshot(self, task_id: str) -> None:
        path = self.run_dir / "tasks" / task_id / "changed_files_snapshot.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"changed_files": []}, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {"envelopes": {}, "claims": {}}
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")


def _task_spec_from_envelope(envelope: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": envelope["task_id"],
        "title": f"Dry-run task from {envelope['source_type']}",
        "role": "mock_worker",
        "executor": "script",
        "worktree": ".",
        "allowed_files": list(envelope.get("allowed_files", [])),
        "forbidden_files": list(envelope.get("forbidden_files", [])),
        "inputs": {"task_envelope_id": envelope["task_envelope_id"], "mode": envelope["mode"]},
        "success_criteria": ["dry-run checkpoint and audit are written"],
        "max_retries": int(envelope.get("max_retries", 0)),
    }


def _mock_success_result(envelope: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": envelope["task_id"],
        "status": "success",
        "summary": "dry-run mock task completed; no business files changed",
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": True, "details": "mock dispatcher"},
        "risks": [],
        "needs_human_review": False,
    }


def _mock_failed_result(envelope: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": envelope["task_id"],
        "status": "failed",
        "summary": "dry-run mock task failed for retry policy test",
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": "mock failure"},
        "risks": ["mock_failure"],
        "needs_human_review": True,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dry-run task dispatcher with claim and retry hardening.")
    parser.add_argument("--run-dir", default=str(DEFAULT_RUN_DIR))
    parser.add_argument("--state", default="")
    sub = parser.add_subparsers(dest="command", required=True)
    enqueue = sub.add_parser("enqueue")
    enqueue.add_argument("--envelope", required=True)
    claim = sub.add_parser("claim")
    claim.add_argument("--worker", required=True)
    complete = sub.add_parser("complete")
    complete.add_argument("--claim", required=True)
    fail = sub.add_parser("fail")
    fail.add_argument("--claim", required=True)
    sub.add_parser("expire-claims")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    dispatcher = TaskDispatcher(run_dir=args.run_dir, state_path=args.state or None)
    if args.command == "enqueue":
        intake = TaskIntakeService(run_dir=args.run_dir)
        envelope = intake.get_envelope(args.envelope)
        if envelope is None:
            print(json.dumps({"ok": False, "error": "envelope not found"}, ensure_ascii=False, indent=2))
            return
        print(json.dumps(dispatcher.enqueue(envelope), ensure_ascii=False, indent=2))
        return
    if args.command == "claim":
        print(json.dumps(dispatcher.claim(args.worker), ensure_ascii=False, indent=2))
        return
    if args.command == "complete":
        print(json.dumps(dispatcher.complete(args.claim), ensure_ascii=False, indent=2))
        return
    if args.command == "fail":
        print(json.dumps(dispatcher.fail(args.claim), ensure_ascii=False, indent=2))
        return
    if args.command == "expire-claims":
        print(json.dumps(dispatcher.expire_claims(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(dispatcher.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
