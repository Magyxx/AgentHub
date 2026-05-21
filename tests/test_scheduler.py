from __future__ import annotations

import unittest

from orchestrator.scheduler import build_execution_batches, describe_batches
from orchestrator.state import TaskSpec


def task(task_id: str, files: list[str], dependencies: list[str] | None = None) -> TaskSpec:
    spec: TaskSpec = {
        "task_id": task_id,
        "title": task_id,
        "role": "qa",
        "executor": "script",
        "worktree": ".",
        "allowed_files": files,
        "forbidden_files": [],
        "inputs": {},
        "success_criteria": [],
    }
    if dependencies:
        spec["dependencies"] = dependencies
    return spec


class SchedulerTest(unittest.TestCase):
    def test_orders_dependencies_in_later_batches(self) -> None:
        batches = build_execution_batches([task("a", []), task("b", [], ["a"])])
        self.assertEqual(describe_batches(batches), [["a"], ["b"]])

    def test_queues_allowed_file_conflicts(self) -> None:
        batches = build_execution_batches([task("a", ["src/x.py"]), task("b", ["src/x.py"])])
        self.assertEqual(describe_batches(batches), [["a"], ["b"]])

    def test_allows_non_overlapping_ready_tasks_in_same_batch(self) -> None:
        batches = build_execution_batches([task("a", ["src/a.py"]), task("b", ["src/b.py"])])
        self.assertEqual(describe_batches(batches), [["a", "b"]])


if __name__ == "__main__":
    unittest.main()
