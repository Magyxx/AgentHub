from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, TypedDict
from uuid import uuid4

from orchestrator.planner import TaskPlan, validate_task_plan, write_task_plan
from orchestrator.state import ExecutorName, TaskSpec

EXECUTOR_ALIASES: dict[str, ExecutorName] = {
    "codex": "codex_exec",
    "codex_exec": "codex_exec",
    "aider": "aider",
    "aider_patch": "aider",
    "openhands": "openhands_docker",
    "openhands_docker": "openhands_docker",
    "script": "script",
    "deepseek": "deepseek_low",
    "deepseek_flash": "deepseek_flash",
    "deepseek_low": "deepseek_low",
    "deepseek_pro": "deepseek_pro",
    "deepseek_pro_1": "deepseek_pro_1",
    "deepseek_pro_2": "deepseek_pro_2",
    "deepseek_pro_3": "deepseek_pro_3",
    "low_cost_executor": "deepseek_low",
}


class ProjectProfile(TypedDict, total=False):
    project_id: str
    project_name: str
    project_type: str
    repo_path: str
    base_branch: str
    default_executor: str
    default_executor_policy: dict[str, Any]
    high_executor: str
    approval_reviewer_executor: str
    patch_executor: str
    mid_executor: str
    mid_executor_1: str
    mid_executor_2: str
    mid_executor_3: str
    simple_executor: str
    script_executor: str
    low_cost_executor: str
    main_dirs: dict[str, str]
    constraints_file: str
    permission_policy_file: str
    forbidden_files: list[str]
    risk_rules: dict[str, list[str]]
    mcp_servers: list[str]


class TaskTemplate(TypedDict):
    template_id: str
    description: str
    default_tasks: list[dict[str, Any]]


def load_project_profile(path: str | Path) -> ProjectProfile:
    profile_path = Path(path)
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    if "project_id" not in profile:
        raise ValueError("project_profile.json must contain project_id")
    if "repo_path" not in profile:
        profile["repo_path"] = "."
    if "base_branch" not in profile:
        profile["base_branch"] = "main"
    if "forbidden_files" not in profile:
        profile["forbidden_files"] = []
    if "task_templates_dir" not in profile:
        profile["task_templates_dir"] = str(profile_path.parent / "task_templates")
    return profile


def load_task_template(path: str | Path) -> TaskTemplate:
    template = json.loads(Path(path).read_text(encoding="utf-8"))
    if "template_id" not in template:
        raise ValueError("task template must contain template_id")
    if not template.get("default_tasks"):
        raise ValueError("task template must contain default_tasks")
    return template


def build_plan_from_profile(
    *,
    profile: ProjectProfile,
    template: TaskTemplate,
    variables: dict[str, str],
    user_requirement: str,
    request_id: str | None = None,
) -> TaskPlan:
    request = request_id or variables.get("request_id") or _slug(user_requirement) or str(uuid4())
    variables = {
        **variables,
        "request_id": request,
        "project_id": profile["project_id"],
        "project_name": profile.get("project_name", profile["project_id"]),
    }
    repo_path = str(Path(profile.get("repo_path", ".")).resolve())
    plan: TaskPlan = {
        "request_id": request,
        "user_requirement": user_requirement,
        "repo_path": repo_path,
        "base_branch": profile.get("base_branch", "main"),
        "tasks": [
            _render_task(profile, raw_task, variables, repo_path)
            for raw_task in template["default_tasks"]
        ],
    }
    validate_task_plan(plan)
    return plan


def generate_plan_file(
    *,
    profile_path: str | Path,
    template_path: str | Path,
    variables: dict[str, str],
    user_requirement: str,
    output_path: str | Path | None = None,
    request_id: str | None = None,
) -> TaskPlan:
    profile = load_project_profile(profile_path)
    template = load_task_template(template_path)
    plan = build_plan_from_profile(
        profile=profile,
        template=template,
        variables=variables,
        user_requirement=user_requirement,
        request_id=request_id,
    )
    target = Path(output_path) if output_path else Path("runs") / plan["request_id"] / "task_plan.json"
    write_task_plan(plan, target)
    return plan


def parse_vars(values: list[str] | None) -> dict[str, str]:
    variables: dict[str, str] = {}
    for value in values or []:
        if "=" not in value:
            raise ValueError(f"--var must use key=value form: {value}")
        key, raw = value.split("=", 1)
        if not key:
            raise ValueError("--var key cannot be empty")
        variables[key] = raw
    return variables


def _render_task(
    profile: ProjectProfile,
    raw_task: dict[str, Any],
    variables: dict[str, str],
    repo_path: str,
) -> TaskSpec:
    task_id = _format(raw_task.get("task_id_pattern") or raw_task.get("task_id"), variables)
    role = _format(raw_task.get("role", ""), variables)
    executor = _resolve_executor(profile, raw_task.get("executor", profile.get("default_executor", "script")))
    allowed_files = [
        _format(pattern, variables) for pattern in raw_task.get("allowed_file_patterns", [])
    ]
    forbidden_files = [
        *profile.get("forbidden_files", []),
        *raw_task.get("forbidden_files", []),
    ]
    inputs = {
        "project_id": profile["project_id"],
        "project_name": profile.get("project_name", profile["project_id"]),
        "project_type": profile.get("project_type", ""),
        "constraints_file": profile.get("constraints_file", ""),
        "user_requirement": variables.get("user_requirement", ""),
        "template_variables": variables,
        **_format_value(raw_task.get("inputs", {}), variables),
    }
    task: TaskSpec = {
        "task_id": task_id,
        "title": _format(raw_task.get("title", task_id), variables),
        "role": role,
        "executor": executor,
        "worktree": repo_path,
        "allowed_files": allowed_files,
        "forbidden_files": forbidden_files,
        "inputs": inputs,
        "success_criteria": [
            _format(item, variables) for item in raw_task.get("success_criteria", [])
        ],
    }
    dependencies = raw_task.get("dependencies")
    if dependencies:
        task["dependencies"] = [_format(item, variables) for item in dependencies]
    commands = raw_task.get("commands")
    if commands:
        task["commands"] = [_format(item, variables) for item in commands]
    if raw_task.get("needs_approval") is not None:
        task["needs_approval"] = bool(raw_task["needs_approval"])
    if raw_task.get("max_retries") is not None:
        task["max_retries"] = int(raw_task["max_retries"])
    if _requires_approval(profile, task):
        task["needs_approval"] = True
    return task


def _resolve_executor(profile: ProjectProfile, executor: str) -> ExecutorName:
    aliases = {
        "default_executor": profile.get("default_executor", "codex_exec"),
        "high_executor": profile.get("high_executor", "codex_exec"),
        "approval_reviewer_executor": profile.get("approval_reviewer_executor", "codex_exec"),
        "patch_executor": profile.get("patch_executor", "aider"),
        "mid_executor": profile.get("mid_executor", "deepseek_pro"),
        "mid_executor_1": profile.get("mid_executor_1", "deepseek_pro_1"),
        "mid_executor_2": profile.get("mid_executor_2", "deepseek_pro_2"),
        "mid_executor_3": profile.get("mid_executor_3", "deepseek_pro_3"),
        "simple_executor": profile.get("simple_executor", "deepseek_flash"),
        "script_executor": profile.get("script_executor", "script"),
        "low_cost_executor": profile.get("low_cost_executor", "deepseek_flash"),
    }
    selected = aliases.get(executor, executor)
    if selected not in EXECUTOR_ALIASES:
        raise ValueError(f"unsupported executor alias: {executor}")
    return EXECUTOR_ALIASES[selected]


def _requires_approval(profile: ProjectProfile, task: TaskSpec) -> bool:
    keywords = profile.get("risk_rules", {}).get("requires_approval_keywords", [])
    text = " ".join(
        [
            task["title"],
            " ".join(task["allowed_files"]),
        ]
    )
    return any(keyword and keyword in text for keyword in keywords)


def _format(value: str, variables: dict[str, str]) -> str:
    try:
        return value.format(**variables)
    except KeyError as exc:
        raise ValueError(f"missing template variable: {exc.args[0]}") from exc


def _format_value(value: Any, variables: dict[str, str]) -> Any:
    if isinstance(value, str):
        return _format(value, variables)
    if isinstance(value, list):
        return [_format_value(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: _format_value(item, variables) for key, item in value.items()}
    return value


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", value).strip("-").lower()
    return slug[:64]
