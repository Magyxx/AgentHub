from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.checkpoints import CheckpointStore
from orchestrator.hooks import HookEngine
from orchestrator.state import ExecutorResult, TaskSpec


class CheckpointAndHookTests(unittest.TestCase):
    def test_checkpoint_store_writes_task_input_and_executor_result(self) -> None:
        task: TaskSpec = {
            "task_id": "task-1",
            "title": "Smoke",
            "role": "qa",
            "executor": "script",
            "worktree": ".",
            "allowed_files": ["out.txt"],
            "forbidden_files": [".env"],
            "inputs": {},
            "success_criteria": ["writes result"],
        }
        result: ExecutorResult = {
            "task_id": "task-1",
            "status": "success",
            "summary": "ok",
            "changed_files": ["out.txt"],
            "commands_run": [],
            "tests": {"passed": True, "details": ""},
            "risks": [],
            "needs_human_review": False,
        }

        with tempfile.TemporaryDirectory() as tmp:
            store = CheckpointStore(tmp)
            store.save_task_input(task)
            store.save_executor_result(result)
            task_input = json.loads((Path(tmp) / "tasks" / "task-1" / "task_input.json").read_text())
            changed = json.loads(
                (Path(tmp) / "tasks" / "task-1" / "changed_files_snapshot.json").read_text()
            )

        self.assertEqual("task-1", task_input["task_id"])
        self.assertEqual(["out.txt"], changed["changed_files"])

    def test_hook_engine_emits_registered_handlers(self) -> None:
        seen = []
        engine = HookEngine()
        engine.register("PreToolRequest", lambda event: seen.append(event.payload["tool"]))

        event = engine.emit("PreToolRequest", actor="test", payload={"tool": "db_read.select"})

        self.assertEqual("PreToolRequest", event.hook_name)
        self.assertEqual(["db_read.select"], seen)


if __name__ == "__main__":
    unittest.main()
