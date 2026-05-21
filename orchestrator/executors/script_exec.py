from __future__ import annotations

import subprocess
from pathlib import Path

from orchestrator.state import ExecutorResult, TaskSpec

from .base import Executor


class ScriptExecutor(Executor):
    name = "script"

    def run(self, task: TaskSpec) -> ExecutorResult:
        worktree = Path(task["worktree"])
        commands = task.get("commands", [])
        outputs: list[str] = []
        passed = True

        for command in commands:
            completed = subprocess.run(
                command,
                cwd=worktree if worktree.exists() else None,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,
            )
            outputs.append(
                f"$ {command}\nexit={completed.returncode}\n"
                f"{completed.stdout[-2000:]}{completed.stderr[-2000:]}"
            )
            if completed.returncode != 0:
                passed = False
                break

        return {
            "task_id": task["task_id"],
            "status": "success" if passed else "failed",
            "summary": "script commands completed" if passed else "script command failed",
            "changed_files": [],
            "commands_run": commands,
            "tests": {"passed": passed, "details": "\n\n".join(outputs) or "no commands"},
            "risks": [] if passed else ["script_failure"],
            "needs_human_review": not passed,
        }
