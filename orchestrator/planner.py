from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypedDict
from uuid import uuid4

from orchestrator.state import ExecutorName, TaskSpec

EXECUTORS: set[str] = {
    "codex_exec",
    "aider",
    "openhands_docker",
    "script",
    "deepseek_flash",
    "deepseek_low",
    "deepseek_pro",
    "deepseek_pro_1",
    "deepseek_pro_2",
    "deepseek_pro_3",
}


class TaskPlan(TypedDict):
    request_id: str
    user_requirement: str
    repo_path: str
    base_branch: str
    tasks: list[TaskSpec]


def load_task_plan(path: str | Path, *, default_repo_path: str | Path = ".") -> TaskPlan:
    plan_path = Path(path)
    payload = json.loads(plan_path.read_text(encoding="utf-8"))
    return normalize_task_plan(payload, default_repo_path=default_repo_path)


def normalize_task_plan(payload: dict[str, Any], *, default_repo_path: str | Path = ".") -> TaskPlan:
    repo_path = str(Path(payload.get("repo_path") or default_repo_path).resolve())
    plan: TaskPlan = {
        "request_id": payload.get("request_id") or str(uuid4()),
        "user_requirement": payload.get("user_requirement") or "Run structured task plan",
        "repo_path": repo_path,
        "base_branch": payload.get("base_branch") or "main",
        "tasks": [_normalize_task(task, repo_path) for task in payload.get("tasks", [])],
    }
    validate_task_plan(plan)
    return plan


def create_default_plan(user_requirement: str, repo_path: str | Path = ".") -> TaskPlan:
    root = str(Path(repo_path).resolve())
    plan: TaskPlan = {
        "request_id": str(uuid4()),
        "user_requirement": user_requirement,
        "repo_path": root,
        "base_branch": "main",
        "tasks": [
            {
                "task_id": "script-smoke-001",
                "title": "Run deterministic smoke check",
                "role": "qa",
                "executor": "script",
                "worktree": root,
                "allowed_files": [],
                "forbidden_files": [".env", "prod_migrations/*"],
                "inputs": {},
                "success_criteria": ["Python can import orchestrator package"],
                "commands": ["python -c \"import orchestrator; print('ok')\""],
            }
        ],
    }
    validate_task_plan(plan)
    return plan


def write_task_plan(plan: TaskPlan, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


def validate_task_plan(plan: TaskPlan) -> None:
    if not plan["tasks"]:
        raise ValueError("task plan must contain at least one task")

    seen: set[str] = set()
    for task in plan["tasks"]:
        _require(task, "task_id")
        _require(task, "title")
        _require(task, "role")
        _require(task, "executor")
        _require(task, "worktree")
        _require(task, "allowed_files")
        _require(task, "forbidden_files")
        _require(task, "inputs")
        _require(task, "success_criteria")

        task_id = task["task_id"]
        if task_id in seen:
            raise ValueError(f"duplicate task_id: {task_id}")
        seen.add(task_id)

        if task["executor"] not in EXECUTORS:
            raise ValueError(f"unsupported executor for {task_id}: {task['executor']}")

    for task in plan["tasks"]:
        for dependency in task.get("dependencies", []):
            if dependency not in seen:
                raise ValueError(f"task {task['task_id']} depends on unknown task {dependency}")


def _normalize_task(raw_task: dict[str, Any], repo_path: str) -> TaskSpec:
    worktree = raw_task.get("worktree") or repo_path
    task: TaskSpec = {
        "task_id": raw_task.get("task_id", ""),
        "title": raw_task.get("title", ""),
        "role": raw_task.get("role", ""),
        "executor": raw_task.get("executor", "script"),
        "worktree": str(Path(worktree).resolve()),
        "allowed_files": list(raw_task.get("allowed_files", [])),
        "forbidden_files": list(raw_task.get("forbidden_files", [])),
        "inputs": dict(raw_task.get("inputs", {})),
        "success_criteria": list(raw_task.get("success_criteria", [])),
    }
    if "dependencies" in raw_task:
        task["dependencies"] = list(raw_task["dependencies"])
    if "commands" in raw_task:
        task["commands"] = list(raw_task["commands"])
    if "needs_approval" in raw_task:
        task["needs_approval"] = bool(raw_task["needs_approval"])
    return task


def _require(task: TaskSpec, key: str) -> None:
    if key not in task:
        raise ValueError(f"task is missing required key: {key}")
    value = task[key]  # type: ignore[literal-required]
    if isinstance(value, str) and not value:
        raise ValueError(f"task has empty required key: {key}")
