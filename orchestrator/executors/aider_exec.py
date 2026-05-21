from __future__ import annotations

import subprocess
from pathlib import Path

from orchestrator.state import ExecutorResult, TaskSpec
from orchestrator.worktree import GitWorktreeManager

from .base import Executor


class AiderPatchExecutor(Executor):
    name = "aider"

    def run(self, task: TaskSpec) -> ExecutorResult:
        worktree = Path(task["worktree"])
        prompt_file = worktree / ".aider-task.md"
        prompt_file.write_text(_build_prompt(task), encoding="utf-8")
        command = [
            "aider",
            "--yes",
            "--no-stream",
            "--message-file",
            str(prompt_file),
            *task["allowed_files"],
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=worktree,
                capture_output=True,
                text=True,
                timeout=1800,
            )
        except FileNotFoundError:
            return _blocked(task, "aider CLI not found")

        passed = completed.returncode == 0
        changed_files = GitWorktreeManager(worktree).changed_files(worktree)
        return {
            "task_id": task["task_id"],
            "status": "needs_review" if passed else "failed",
            "summary": "aider patch completed" if passed else "aider patch failed",
            "changed_files": changed_files if passed else [],
            "commands_run": [" ".join(command)],
            "tests": {
                "passed": passed,
                "details": (completed.stdout + completed.stderr)[-4000:],
            },
            "risks": ["diff_requires_review"] if passed else ["aider_failure"],
            "needs_human_review": True,
        }


def _build_prompt(task: TaskSpec) -> str:
    return (
        f"# Task {task['task_id']}\n\n"
        f"{task['title']}\n\n"
        f"Allowed files:\n{task['allowed_files']}\n\n"
        f"Forbidden files:\n{task['forbidden_files']}\n\n"
        f"Inputs:\n{task['inputs']}\n\n"
        f"Success criteria:\n{task['success_criteria']}\n"
    )


def _blocked(task: TaskSpec, reason: str) -> ExecutorResult:
    return {
        "task_id": task["task_id"],
        "status": "blocked",
        "summary": reason,
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": reason},
        "risks": ["executor_unavailable"],
        "needs_human_review": True,
    }
