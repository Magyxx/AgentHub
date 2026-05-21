from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from orchestrator.approval_store import SQLiteApprovalStore
from orchestrator.audit import AuditLogger
from orchestrator.audit import utc_now
from orchestrator.checkpoints import CheckpointStore
from orchestrator.executors import ExecutorPool
from orchestrator.file_locks import FileLockManager
from orchestrator.registries import default_executor_registry
from orchestrator.results import (
    enforce_allowed_files,
    enforce_result_contract,
    merge_changed_files,
)
from orchestrator.scheduler import build_execution_batches, describe_batches
from orchestrator.state import ExecutorResult, ProjectState, TaskRun, TaskSpec
from orchestrator.state_store import SQLiteStateStore
from orchestrator.worktree import GitWorktreeManager


def initial_state(user_requirement: str, repo_path: str, base_branch: str = "main") -> ProjectState:
    return {
        "request_id": str(uuid4()),
        "user_requirement": user_requirement,
        "repo_path": repo_path,
        "base_branch": base_branch,
        "spec": {},
        "architecture_decisions": [],
        "tasks": [],
        "running_tasks": {},
        "completed_tasks": {},
        "failed_tasks": {},
        "worktrees": {},
        "file_locks": {},
        "integration_plan": {},
        "merge_result": {},
        "test_result": {},
        "approvals": [],
        "audit_log": [],
    }


class LocalProjectGraph:
    """Dependency-free runner mirroring the intended LangGraph node sequence."""

    def __init__(
        self,
        *,
        store: SQLiteStateStore | None = None,
        audit: AuditLogger | None = None,
        executor_pool: ExecutorPool | None = None,
        approval_store: SQLiteApprovalStore | None = None,
        checkpoint_store: CheckpointStore | None = None,
        max_workers: int = 4,
    ) -> None:
        self.store = store or SQLiteStateStore()
        self.audit = audit or AuditLogger("runs/audit.jsonl")
        self.approval_store = approval_store or SQLiteApprovalStore()
        self.checkpoint_store = checkpoint_store
        self.max_workers = max(1, max_workers)
        self.executor_pool = executor_pool or default_executor_registry().create_pool()
        self.file_locks = FileLockManager()

    def run(self, state: ProjectState) -> ProjectState:
        self._record(state, "intake", {"requirement": state["user_requirement"]})
        state = self.clarify_or_assume(state)
        state = self.architect_plan(state)
        state = self.split_tasks(state)
        state = self.create_worktrees(state)
        state = self.route_executors(state)
        state = self.execute_task_batches(state)
        state = self.collect_results(state)
        state = self.review_diffs(state)
        state = self.run_integration_tests(state)
        state = self.human_approval(state)
        self.store.save(state["request_id"], state)
        return state

    def clarify_or_assume(self, state: ProjectState) -> ProjectState:
        state["spec"] = {
            "assumptions": [
                "V1 runs locally with standard library fallback.",
                "LangGraph, Redis, Postgres, and MCP SDK are production wiring steps.",
            ]
        }
        self._record(state, "clarify_or_assume", state["spec"])
        return state

    def architect_plan(self, state: ProjectState) -> ProjectState:
        state["architecture_decisions"] = [
            {"decision": "LangGraph owns durable scheduling state."},
            {"decision": "Executor Pool routes Codex, Aider, OpenHands, and scripts."},
            {"decision": "MCP exposes capabilities; approvals and isolation enforce safety."},
            {"decision": "Git worktree plus file locks isolate concurrent code changes."},
        ]
        self._record(state, "architect_plan", {"count": len(state["architecture_decisions"])})
        return state

    def split_tasks(self, state: ProjectState) -> ProjectState:
        if state["tasks"]:
            return state
        repo = Path(state["repo_path"])
        state["tasks"] = [
            {
                "task_id": "script-smoke-001",
                "title": "Run deterministic smoke check",
                "role": "qa",
                "executor": "script",
                "worktree": str(repo),
                "allowed_files": [],
                "forbidden_files": [".env", "prod_migrations/*"],
                "inputs": {},
                "success_criteria": ["Python can import orchestrator package"],
                "commands": ["python -c \"import orchestrator; print('ok')\""],
            }
        ]
        self._record(state, "split_tasks", {"tasks": [task["task_id"] for task in state["tasks"]]})
        return state

    def create_worktrees(self, state: ProjectState) -> ProjectState:
        for task in state["tasks"]:
            state["worktrees"][task["task_id"]] = task["worktree"]
        self._record(state, "create_worktrees", state["worktrees"])
        return state

    def route_executors(self, state: ProjectState) -> ProjectState:
        counts: dict[str, int] = {}
        for task in state["tasks"]:
            counts[task["executor"]] = counts.get(task["executor"], 0) + 1
        state["integration_plan"]["executor_routes"] = counts
        self._record(state, "route_executors", counts)
        return state

    def execute_task_batches(self, state: ProjectState) -> ProjectState:
        batches = build_execution_batches(state["tasks"])
        state["integration_plan"]["execution_batches"] = describe_batches(batches)
        self._record(
            state,
            "execution_batches_planned",
            {"batches": state["integration_plan"]["execution_batches"]},
        )
        for index, batch in enumerate(batches, start=1):
            self._record(
                state,
                "execution_batch_started",
                {"batch": index, "tasks": [task["task_id"] for task in batch]},
            )
            state = self.parallel_execute_tasks(batch, state)
            self._record(
                state,
                "execution_batch_finished",
                {"batch": index, "tasks": [task["task_id"] for task in batch]},
            )
        return state

    def parallel_execute_tasks(
        self,
        tasks: Iterable[TaskSpec],
        state: ProjectState,
    ) -> ProjectState:
        futures = {}
        acquired: dict[str, TaskSpec] = {}
        batch_tasks = list(tasks)
        executor = (
            ThreadPoolExecutor(max_workers=min(self.max_workers, len(batch_tasks)))
            if len(batch_tasks) > 1
            else None
        )

        try:
            for task in batch_tasks:
                if self.checkpoint_store is not None:
                    self.checkpoint_store.save_task_input(task)
                blocked_dependency = self._first_failed_dependency(task, state)
                if blocked_dependency:
                    result = _dependency_blocked_result(task, blocked_dependency)
                    state["failed_tasks"][task["task_id"]] = result
                    self._record(state, "task_blocked", result)
                    continue

                if task.get("needs_approval"):
                    approval = self.approval_store.create_or_get_pending(
                        request_id=state["request_id"],
                        task_id=task["task_id"],
                        action="execute_high_risk_task",
                        reason=f"Task requires approval before execution: {task['title']}",
                    )
                    state["approvals"].append(approval)
                    result = _approval_blocked_result(task, approval["approval_id"])
                    state["failed_tasks"][task["task_id"]] = result
                    self._record(state, "task_approval_required", approval)
                    continue

                if not self.file_locks.can_acquire(task):
                    state["failed_tasks"][task["task_id"]] = _failed_lock_result(task)
                    continue
                self.file_locks.acquire(task)
                acquired[task["task_id"]] = task
                state["file_locks"] = dict(self.file_locks.locks)
                state["running_tasks"][task["task_id"]] = _task_run(task)
                before = _snapshot_allowed_files(task)
                self._record(state, "task_started", {"task_id": task["task_id"]})

                if executor is None:
                    result, attempts = self._run_task_with_retries(task, before)
                    state = self._finish_task(state, task, result, attempts)
                    acquired.pop(task["task_id"], None)
                else:
                    future = executor.submit(self._run_task_with_retries, task, before)
                    futures[future] = task

            if futures:
                for future in as_completed(futures):
                    task = futures[future]
                    result, attempts = future.result()
                    state = self._finish_task(state, task, result, attempts)
                    acquired.pop(task["task_id"], None)
        finally:
            if executor is not None:
                executor.shutdown(wait=True)

        for task_id, task in list(acquired.items()):
            self.file_locks.release(task_id)
            state["running_tasks"].pop(task_id, None)
            state["file_locks"] = dict(self.file_locks.locks)
        return state

    def collect_results(self, state: ProjectState) -> ProjectState:
        self._record(
            state,
            "collect_results",
            {
                "completed": list(state["completed_tasks"]),
                "failed": list(state["failed_tasks"]),
            },
        )
        return state

    def review_diffs(self, state: ProjectState) -> ProjectState:
        needs_review = [
            task_id
            for task_id, result in {**state["completed_tasks"], **state["failed_tasks"]}.items()
            if result["needs_human_review"]
        ]
        state["integration_plan"]["needs_review"] = needs_review
        self._record(state, "review_diffs", {"needs_review": needs_review})
        return state

    def run_integration_tests(self, state: ProjectState) -> ProjectState:
        state["test_result"] = {
            "passed": not state["failed_tasks"],
            "details": "local skeleton integration check",
        }
        self._record(state, "run_integration_tests", state["test_result"])
        return state

    def human_approval(self, state: ProjectState) -> ProjectState:
        if not state["failed_tasks"]:
            approval = self.approval_store.create_or_get_pending(
                request_id=state["request_id"],
                task_id="integration",
                action="merge_to_main",
                reason="Integration tests passed; merge to main requires approval",
            )
            state["approvals"].append(approval)
            state["merge_result"] = {
                "status": "approval_required",
                "approval_id": approval["approval_id"],
                "reason": "merge_to_main requires human approval",
            }
            self._record(state, "merge_approval_required", approval)
            return state
        state["merge_result"] = {
            "status": "not_merged",
            "reason": "failed tasks must be resolved before merge approval",
        }
        self._record(state, "human_approval", state["merge_result"])
        return state

    def _record(self, state: ProjectState, event_type: str, payload: dict) -> None:
        event = self.audit.record(
            request_id=state["request_id"],
            event_type=event_type,
            actor="orchestrator",
            payload=payload,
        )
        state["audit_log"].append(event)
        self.store.save(state["request_id"], state)

    def _first_failed_dependency(self, task: TaskSpec, state: ProjectState) -> str | None:
        for dependency in task.get("dependencies", []):
            if dependency in state["failed_tasks"]:
                return dependency
        return None

    def _post_process_result(
        self,
        task: TaskSpec,
        result: ExecutorResult,
        before: dict[str, str | None],
    ) -> ExecutorResult:
        snapshot_changed_files = _changed_allowed_files(task, before)
        git_changed_files = GitWorktreeManager(task["worktree"]).changed_files(task["worktree"])
        result = merge_changed_files(
            result,
            git_changed_files=git_changed_files,
            snapshot_changed_files=snapshot_changed_files,
        )
        result = enforce_result_contract(result, task)
        result = enforce_allowed_files(result, task)
        return result

    def _run_task_with_retries(
        self,
        task: TaskSpec,
        before: dict[str, str | None],
    ) -> tuple[ExecutorResult, int]:
        max_retries = max(0, int(task.get("max_retries", 0)))
        attempts = 0
        last_result: ExecutorResult | None = None
        for attempt in range(max_retries + 1):
            attempts = attempt + 1
            result = self.executor_pool.run(task)
            result = self._post_process_result(task, result, before)
            last_result = result
            if result["status"] == "success":
                break
        assert last_result is not None
        if attempts > 1:
            last_result["risks"] = sorted(set([*last_result["risks"], "task_retried"]))
            last_result["tests"]["details"] = (
                f"{last_result['tests'].get('details', '')}\nAttempts: {attempts}"
            ).strip()
        return last_result, attempts

    def _finish_task(
        self,
        state: ProjectState,
        task: TaskSpec,
        result: ExecutorResult,
        attempts: int,
    ) -> ProjectState:
        self.file_locks.release(task["task_id"])
        state["file_locks"] = dict(self.file_locks.locks)
        state["running_tasks"].pop(task["task_id"], None)
        bucket = state["completed_tasks"] if result["status"] == "success" else state["failed_tasks"]
        bucket[task["task_id"]] = result
        if self.checkpoint_store is not None:
            self.checkpoint_store.save_executor_result(result)
        self._record(state, "task_finished", {"result": result, "attempts": attempts})
        return state


def _failed_lock_result(task: TaskSpec) -> ExecutorResult:
    return {
        "task_id": task["task_id"],
        "status": "blocked",
        "summary": "file lock conflict",
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": "overlapping allowed_files"},
        "risks": ["file_lock_conflict"],
        "needs_human_review": True,
    }


def _dependency_blocked_result(task: TaskSpec, dependency: str) -> ExecutorResult:
    return {
        "task_id": task["task_id"],
        "status": "blocked",
        "summary": f"dependency failed or was blocked: {dependency}",
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": f"blocked by {dependency}"},
        "risks": ["dependency_failed"],
        "needs_human_review": True,
    }


def _approval_blocked_result(task: TaskSpec, approval_id: str) -> ExecutorResult:
    return {
        "task_id": task["task_id"],
        "status": "blocked",
        "summary": f"approval required before execution: {approval_id}",
        "changed_files": [],
        "commands_run": [],
        "tests": {"passed": False, "details": f"approval_id={approval_id}"},
        "risks": ["approval_required"],
        "needs_human_review": True,
    }


def _task_run(task: TaskSpec) -> TaskRun:
    return {
        "task_id": task["task_id"],
        "status": "running",
        "executor": task["executor"],
        "started_at": utc_now(),
        "worktree": task["worktree"],
    }


def _snapshot_allowed_files(task: TaskSpec) -> dict[str, str | None]:
    snapshot: dict[str, str | None] = {}
    root = Path(task["worktree"])
    for allowed_file in task["allowed_files"]:
        path = root / allowed_file
        if path.is_file():
            snapshot[allowed_file] = sha256(path.read_bytes()).hexdigest()
        else:
            snapshot[allowed_file] = None
    return snapshot


def _changed_allowed_files(task: TaskSpec, before: dict[str, str | None]) -> list[str]:
    changed: list[str] = []
    root = Path(task["worktree"])
    for allowed_file, previous_hash in before.items():
        path = root / allowed_file
        current_hash = sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        if current_hash != previous_hash:
            changed.append(allowed_file)
    return changed
