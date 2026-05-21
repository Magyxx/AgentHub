from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from orchestrator.state import ExecutorName, ExecutorResult, TaskSpec


class Executor(ABC):
    name: ExecutorName

    @abstractmethod
    def run(self, task: TaskSpec) -> ExecutorResult:
        raise NotImplementedError


@dataclass
class ExecutorPool:
    executors: dict[ExecutorName, Executor]

    def run(self, task: TaskSpec) -> ExecutorResult:
        executor = self.executors.get(task["executor"])
        if executor is None:
            return {
                "task_id": task["task_id"],
                "status": "failed",
                "summary": f"no executor registered for {task['executor']}",
                "changed_files": [],
                "commands_run": [],
                "tests": {"passed": False, "details": "missing executor"},
                "risks": ["executor_not_registered"],
                "needs_human_review": True,
            }
        return executor.run(task)
