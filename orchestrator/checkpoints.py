from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from orchestrator.state import ExecutorResult, TaskSpec


class CheckpointStore:
    """Persist per-task evidence without replacing the main state store."""

    def __init__(self, run_dir: str | Path) -> None:
        self.run_dir = Path(run_dir)

    def task_dir(self, task_id: str) -> Path:
        path = self.run_dir / "tasks" / task_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_task_input(self, task: TaskSpec) -> Path:
        return self._write_json(task["task_id"], "task_input.json", task)

    def save_executor_result(self, result: ExecutorResult) -> Path:
        path = self._write_json(result["task_id"], "executor_result.json", result)
        if result.get("changed_files"):
            self._write_json(
                result["task_id"],
                "changed_files_snapshot.json",
                {"changed_files": result["changed_files"]},
            )
        return path

    def save_review_result(self, task_id: str, review: dict[str, Any]) -> Path:
        return self._write_json(task_id, "review_result.json", review)

    def append_transcript(self, task_id: str, event: dict[str, Any]) -> Path:
        path = self.task_dir(task_id) / "executor_transcript.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        return path

    def _write_json(self, task_id: str, name: str, payload: dict[str, Any]) -> Path:
        path = self.task_dir(task_id) / name
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
