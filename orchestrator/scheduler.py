from __future__ import annotations

from orchestrator.state import TaskSpec


def build_execution_batches(tasks: list[TaskSpec]) -> list[list[TaskSpec]]:
    """Group tasks into dependency-safe batches with no allowed_files overlap."""

    remaining = {task["task_id"]: task for task in tasks}
    completed: set[str] = set()
    batches: list[list[TaskSpec]] = []

    while remaining:
        batch: list[TaskSpec] = []
        batch_files: set[str] = set()

        for task_id, task in list(remaining.items()):
            dependencies = set(task.get("dependencies", []))
            if not dependencies.issubset(completed):
                continue

            allowed_files = set(task["allowed_files"])
            if allowed_files.intersection(batch_files):
                continue

            batch.append(task)
            batch_files.update(allowed_files)
            del remaining[task_id]

        if not batch:
            blocked = {
                task_id: sorted(set(task.get("dependencies", [])) - completed)
                for task_id, task in remaining.items()
            }
            raise ValueError(f"cannot schedule tasks because dependencies are blocked: {blocked}")

        completed.update(task["task_id"] for task in batch)
        batches.append(batch)

    return batches


def describe_batches(batches: list[list[TaskSpec]]) -> list[list[str]]:
    return [[task["task_id"] for task in batch] for batch in batches]
