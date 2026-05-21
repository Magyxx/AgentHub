from __future__ import annotations

import json
import subprocess
from pathlib import Path

from orchestrator.results import parse_codex_jsonl_result
from orchestrator.state import ExecutorResult, TaskSpec

from .base import Executor


class CodexExecExecutor(Executor):
    name = "codex_exec"

    def __init__(self, schema_path: str = "schemas/executor_result.schema.json") -> None:
        self.schema_path = schema_path

    def run(self, task: TaskSpec) -> ExecutorResult:
        worktree = Path(task["worktree"])
        task_file = worktree / ".task.json"
        task_file.write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
        command = [
            "codex",
            "exec",
            "--cd",
            str(worktree),
            "--json",
            "--sandbox",
            "workspace-write",
            "--output-schema",
            str(Path(self.schema_path).resolve()),
            (
                "Complete the task in .task.json. Only modify files listed in allowed_files. "
                "Run the requested tests. Final output must match executor_result schema."
            ),
        ]

        try:
            completed = subprocess.run(
                command,
                cwd=worktree,
                capture_output=True,
                text=True,
                timeout=3600,
            )
        except FileNotFoundError:
            return _unavailable_result(task, "codex CLI not found")

        if completed.returncode != 0:
            return {
                "task_id": task["task_id"],
                "status": "failed",
                "summary": "codex exec failed",
                "changed_files": [],
                "commands_run": [" ".join(command)],
                "tests": {"passed": False, "details": completed.stderr[-4000:]},
                "risks": ["codex_exec_failure"],
                "needs_human_review": True,
            }

        parsed = parse_codex_jsonl_result(completed.stdout, task["task_id"])
        if parsed is not None:
            if " ".join(command) not in parsed["commands_run"]:
                parsed["commands_run"].insert(0, " ".join(command))
            return parsed

        return {
            "task_id": task["task_id"],
            "status": "needs_review",
            "summary": "codex exec completed but no schema-shaped final JSON was found",
            "changed_files": [],
            "commands_run": [" ".join(command)],
            "tests": {"passed": True, "details": completed.stdout[-4000:]},
            "risks": ["codex_jsonl_final_result_missing"],
            "needs_human_review": True,
        }


def _unavailable_result(task: TaskSpec, reason: str) -> ExecutorResult:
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
