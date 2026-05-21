from __future__ import annotations

from orchestrator.state import ExecutorResult, TaskSpec

from .base import Executor


class OpenHandsDockerExecutor(Executor):
    name = "openhands_docker"

    def run(self, task: TaskSpec) -> ExecutorResult:
        return {
            "task_id": task["task_id"],
            "status": "blocked",
            "summary": "OpenHands Docker adapter is reserved for V2 wiring",
            "changed_files": [],
            "commands_run": [],
            "tests": {"passed": False, "details": "configure Docker runtime before enabling"},
            "risks": ["docker_runtime_not_configured"],
            "needs_human_review": True,
        }
