from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict

ExecutorName = Literal[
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
]
TaskStatus = Literal["pending", "running", "success", "failed", "blocked", "needs_review"]


class TaskSpec(TypedDict):
    task_id: str
    title: str
    role: str
    executor: ExecutorName
    worktree: str
    allowed_files: list[str]
    forbidden_files: list[str]
    inputs: dict[str, Any]
    success_criteria: list[str]
    dependencies: NotRequired[list[str]]
    commands: NotRequired[list[str]]
    needs_approval: NotRequired[bool]
    max_retries: NotRequired[int]


class TaskRun(TypedDict):
    task_id: str
    status: TaskStatus
    executor: ExecutorName
    started_at: str
    finished_at: NotRequired[str]
    worktree: str


class ExecutorResult(TypedDict):
    task_id: str
    status: TaskStatus
    summary: str
    changed_files: list[str]
    commands_run: list[str]
    tests: dict[str, Any]
    risks: list[str]
    needs_human_review: bool


class ApprovalRequest(TypedDict):
    approval_id: str
    request_id: NotRequired[str]
    task_id: str
    action: str
    reason: str
    status: Literal["pending", "approved", "rejected"]
    created_at: str
    decided_at: NotRequired[str]


class AuditEvent(TypedDict):
    event_id: str
    request_id: str
    event_type: str
    actor: str
    payload: dict[str, Any]
    created_at: str


class ProjectState(TypedDict):
    request_id: str
    user_requirement: str
    repo_path: str
    base_branch: str
    spec: dict[str, Any]
    architecture_decisions: list[dict[str, Any]]
    tasks: list[TaskSpec]
    running_tasks: dict[str, TaskRun]
    completed_tasks: dict[str, ExecutorResult]
    failed_tasks: dict[str, ExecutorResult]
    worktrees: dict[str, str]
    file_locks: dict[str, str]
    integration_plan: dict[str, Any]
    merge_result: dict[str, Any]
    test_result: dict[str, Any]
    approvals: list[ApprovalRequest]
    audit_log: list[AuditEvent]
