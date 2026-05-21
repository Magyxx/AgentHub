from __future__ import annotations

from dataclasses import dataclass, field

from orchestrator.state import TaskSpec


@dataclass
class FileLockManager:
    locks: dict[str, str] = field(default_factory=dict)

    def can_acquire(self, task: TaskSpec) -> bool:
        return all(path not in self.locks for path in task["allowed_files"])

    def acquire(self, task: TaskSpec) -> None:
        if not self.can_acquire(task):
            locked = [path for path in task["allowed_files"] if path in self.locks]
            raise ValueError(f"task {task['task_id']} overlaps locked files: {locked}")
        for path in task["allowed_files"]:
            self.locks[path] = task["task_id"]

    def release(self, task_id: str) -> None:
        for path, owner in list(self.locks.items()):
            if owner == task_id:
                del self.locks[path]
