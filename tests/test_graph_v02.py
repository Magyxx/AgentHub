from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.audit import AuditLogger
from orchestrator.approval_store import SQLiteApprovalStore
from orchestrator.executors.base import Executor, ExecutorPool
from orchestrator.graph import LocalProjectGraph, initial_state
from orchestrator.state import ExecutorResult, TaskSpec
from orchestrator.state_store import SQLiteStateStore


class GraphV02Test(unittest.TestCase):
    def test_preserves_batches_and_records_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = initial_state("write file", str(root))
            state["tasks"] = [
                {
                    "task_id": "write-out",
                    "title": "Write output",
                    "role": "qa",
                    "executor": "script",
                    "worktree": str(root),
                    "allowed_files": ["out.txt"],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": ["out.txt changed"],
                    "commands": [
                        "python -c \"from pathlib import Path; Path('out.txt').write_text('ok')\""
                    ],
                }
            ]
            graph = LocalProjectGraph(
                store=SQLiteStateStore(root / "state.db"),
                audit=AuditLogger(root / "audit.jsonl"),
                approval_store=SQLiteApprovalStore(root / "approvals.db"),
            )

            final_state = graph.run(state)

        result = final_state["completed_tasks"]["write-out"]
        self.assertEqual(result["changed_files"], ["out.txt"])
        self.assertEqual(final_state["integration_plan"]["execution_batches"], [["write-out"]])

    def test_fails_task_that_reports_changes_outside_allowed_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            state = initial_state("bad change", str(root))
            state["tasks"] = [
                {
                    "task_id": "bad-change",
                    "title": "Bad change",
                    "role": "qa",
                    "executor": "script",
                    "worktree": str(root),
                    "allowed_files": ["allowed.txt"],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": [],
                    "commands": [],
                }
            ]
            graph = LocalProjectGraph(
                store=SQLiteStateStore(root / "state.db"),
                audit=AuditLogger(root / "audit.jsonl"),
                approval_store=SQLiteApprovalStore(root / "approvals.db"),
                executor_pool=ExecutorPool({"script": OutsideAllowedExecutor()}),
            )

            final_state = graph.run(state)

        result = final_state["failed_tasks"]["bad-change"]
        self.assertEqual(result["status"], "failed")
        self.assertIn("modified_files_outside_allowed_files", result["risks"])


class OutsideAllowedExecutor(Executor):
    name = "script"

    def run(self, task: TaskSpec) -> ExecutorResult:
        return {
            "task_id": task["task_id"],
            "status": "success",
            "summary": "reported outside file",
            "changed_files": ["outside.txt"],
            "commands_run": [],
            "tests": {"passed": True, "details": "ok"},
            "risks": [],
            "needs_human_review": False,
        }


if __name__ == "__main__":
    unittest.main()
