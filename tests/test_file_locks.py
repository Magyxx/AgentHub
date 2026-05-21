from __future__ import annotations

import unittest

from orchestrator.file_locks import FileLockManager
from orchestrator.state import TaskSpec


def task(task_id: str, files: list[str]) -> TaskSpec:
    return {
        "task_id": task_id,
        "title": task_id,
        "role": "test",
        "executor": "script",
        "worktree": ".",
        "allowed_files": files,
        "forbidden_files": [],
        "inputs": {},
        "success_criteria": [],
    }


class FileLockManagerTest(unittest.TestCase):
    def test_rejects_overlapping_allowed_files(self) -> None:
        locks = FileLockManager()
        locks.acquire(task("a", ["src/parser.py"]))
        self.assertFalse(locks.can_acquire(task("b", ["src/parser.py"])))

    def test_releases_task_locks(self) -> None:
        locks = FileLockManager()
        locks.acquire(task("a", ["src/parser.py"]))
        locks.release("a")
        self.assertTrue(locks.can_acquire(task("b", ["src/parser.py"])))


if __name__ == "__main__":
    unittest.main()
