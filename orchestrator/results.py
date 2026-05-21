from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from orchestrator.state import ExecutorResult, TaskSpec

REQUIRED_RESULT_KEYS = {
    "task_id",
    "status",
    "summary",
    "changed_files",
    "commands_run",
    "tests",
    "risks",
    "needs_human_review",
}

VALID_STATUSES = {"pending", "running", "success", "failed", "blocked", "needs_review"}


def parse_codex_jsonl_result(output: str, task_id: str) -> ExecutorResult | None:
    """Extract the last executor result-shaped object from Codex JSONL output."""

    found: list[ExecutorResult] = []
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        found.extend(_find_result_objects(payload, task_id))
    return found[-1] if found else None


def validate_executor_result(result: ExecutorResult) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED_RESULT_KEYS - set(result))
    if missing:
        errors.append(f"missing keys: {missing}")
    extra = sorted(set(result) - REQUIRED_RESULT_KEYS)
    if extra:
        errors.append(f"unexpected keys: {extra}")
    if result.get("status") not in VALID_STATUSES:
        errors.append(f"invalid status: {result.get('status')}")
    if not isinstance(result.get("changed_files"), list):
        errors.append("changed_files must be a list")
    if not isinstance(result.get("commands_run"), list):
        errors.append("commands_run must be a list")
    if not isinstance(result.get("risks"), list):
        errors.append("risks must be a list")
    tests = result.get("tests")
    if not isinstance(tests, dict):
        errors.append("tests must be an object")
    else:
        if not isinstance(tests.get("passed"), bool):
            errors.append("tests.passed must be a boolean")
        if not isinstance(tests.get("details"), str):
            errors.append("tests.details must be a string")
    if not isinstance(result.get("needs_human_review"), bool):
        errors.append("needs_human_review must be a boolean")
    return errors


def enforce_result_contract(result: ExecutorResult, task: TaskSpec) -> ExecutorResult:
    errors = validate_executor_result(result)
    if not errors:
        return result
    normalized = _base_failure(task, "executor result contract violation")
    normalized["tests"]["details"] = "; ".join(errors)
    normalized["risks"] = ["executor_result_schema_violation"]
    return normalized


def merge_changed_files(
    result: ExecutorResult,
    *,
    git_changed_files: Iterable[str] = (),
    snapshot_changed_files: Iterable[str] = (),
) -> ExecutorResult:
    merged = _dedupe_paths(
        [
            *result.get("changed_files", []),
            *git_changed_files,
            *snapshot_changed_files,
        ]
    )
    result["changed_files"] = merged
    return result


def enforce_allowed_files(result: ExecutorResult, task: TaskSpec) -> ExecutorResult:
    violations = changed_files_outside_allowed(task, result.get("changed_files", []))
    if not violations:
        return result

    result["status"] = "failed"
    result["needs_human_review"] = True
    result["risks"] = _dedupe_strings(
        [*result.get("risks", []), "modified_files_outside_allowed_files"]
    )
    tests = result.get("tests", {"passed": False, "details": ""})
    tests["passed"] = False
    details = tests.get("details", "")
    tests["details"] = f"{details}\nOutside allowed_files: {violations}".strip()
    result["tests"] = tests
    return result


def changed_files_outside_allowed(task: TaskSpec, changed_files: Iterable[str]) -> list[str]:
    allowed = {_normalize_path(path) for path in task["allowed_files"]}
    if not allowed:
        return [_normalize_path(path) for path in changed_files if _normalize_path(path)]
    return [
        normalized
        for normalized in (_normalize_path(path) for path in changed_files)
        if normalized and normalized not in allowed
    ]


def _find_result_objects(payload: Any, task_id: str) -> list[ExecutorResult]:
    found: list[ExecutorResult] = []
    if isinstance(payload, dict):
        maybe = _coerce_result(payload, task_id)
        if maybe:
            found.append(maybe)
        for value in payload.values():
            found.extend(_find_result_objects(value, task_id))
    elif isinstance(payload, list):
        for item in payload:
            found.extend(_find_result_objects(item, task_id))
    elif isinstance(payload, str):
        text = payload.strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                found.extend(_find_result_objects(json.loads(text), task_id))
            except json.JSONDecodeError:
                pass
    return found


def _coerce_result(payload: dict[str, Any], task_id: str) -> ExecutorResult | None:
    if not REQUIRED_RESULT_KEYS.issubset(payload):
        return None
    result: ExecutorResult = {
        "task_id": str(payload.get("task_id") or task_id),
        "status": payload.get("status"),
        "summary": str(payload.get("summary", "")),
        "changed_files": list(payload.get("changed_files", [])),
        "commands_run": list(payload.get("commands_run", [])),
        "tests": dict(payload.get("tests", {})),
        "risks": list(payload.get("risks", [])),
        "needs_human_review": bool(payload.get("needs_human_review")),
    }
    return result if not validate_executor_result(result) else None


def _base_failure(task: TaskSpec, summary: str) -> ExecutorResult:
    return {
        "task_id": task["task_id"],
        "status": "failed",
        "summary": summary,
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": summary},
        "risks": [],
        "needs_human_review": True,
    }


def _dedupe_paths(paths: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for path in paths:
        normalized = _normalize_path(path)
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def _dedupe_strings(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _normalize_path(path: str) -> str:
    return Path(path.replace("\\", "/")).as_posix().lstrip("./")
