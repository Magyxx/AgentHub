from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.approval_store import SQLiteApprovalStore
from orchestrator.audit import AuditLogger
from orchestrator.executors.base import Executor, ExecutorPool
from orchestrator.graph import LocalProjectGraph, initial_state
from orchestrator.state import ExecutorResult, TaskSpec
from orchestrator.state_store import SQLiteStateStore


class GraphV1Test(unittest.TestCase):
    def test_retries_failed_task_until_success(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            executor = FlakyExecutor()
            state = initial_state("retry", str(root))
            state["tasks"] = [
                {
                    "task_id": "flaky",
                    "title": "Flaky",
                    "role": "qa",
                    "executor": "script",
                    "worktree": str(root),
                    "allowed_files": [],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": [],
                    "commands": [],
                    "max_retries": 1,
                }
            ]
            graph = LocalProjectGraph(
                store=SQLiteStateStore(root / "state.db"),
                audit=AuditLogger(root / "audit.jsonl"),
                approval_store=SQLiteApprovalStore(root / "approvals.db"),
                executor_pool=ExecutorPool({"script": executor}),
            )

            final_state = graph.run(state)

        self.assertIn("flaky", final_state["completed_tasks"])
        self.assertEqual(executor.calls, 2)
        self.assertIn("task_retried", final_state["completed_tasks"]["flaky"]["risks"])

    def test_task_needing_approval_is_blocked_and_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            approvals = SQLiteApprovalStore(root / "approvals.db")
            state = initial_state("approval", str(root))
            state["tasks"] = [
                {
                    "task_id": "danger",
                    "title": "Danger",
                    "role": "ops",
                    "executor": "script",
                    "worktree": str(root),
                    "allowed_files": [],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": [],
                    "commands": [],
                    "needs_approval": True,
                }
            ]
            graph = LocalProjectGraph(
                store=SQLiteStateStore(root / "state.db"),
                audit=AuditLogger(root / "audit.jsonl"),
                approval_store=approvals,
            )

            final_state = graph.run(state)
            pending = approvals.list(status="pending")

        self.assertIn("danger", final_state["failed_tasks"])
        self.assertEqual(pending[0]["task_id"], "danger")


class FlakyExecutor(Executor):
    name = "script"

    def __init__(self) -> None:
        self.calls = 0

    def run(self, task: TaskSpec) -> ExecutorResult:
        self.calls += 1
        return {
            "task_id": task["task_id"],
            "status": "success" if self.calls == 2 else "failed",
            "summary": "ok" if self.calls == 2 else "fail",
            "changed_files": [],
            "commands_run": [],
            "tests": {"passed": self.calls == 2, "details": "attempt"},
            "risks": [],
            "needs_human_review": False,
        }


if __name__ == "__main__":
    unittest.main()
