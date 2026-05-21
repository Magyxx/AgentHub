from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any

from orchestrator.llm_providers import DeepSeekClient, DeepSeekConfig
from orchestrator.state import ExecutorResult, TaskSpec

from .base import Executor


class DeepSeekModelExecutor(Executor):
    name = "deepseek_flash"

    def __init__(
        self,
        *,
        name: str,
        default_model: str,
        model_env: str,
        task_tier: str,
        client: DeepSeekClient | None = None,
    ) -> None:
        self.name = name  # type: ignore[assignment]
        self.task_tier = task_tier
        config = DeepSeekConfig.from_env(model_env=model_env, default_model=default_model)
        self.client = client or (DeepSeekClient(config) if config else None)
        self.model = config.model if config else default_model

    def run(self, task: TaskSpec) -> ExecutorResult:
        if self.client is None:
            return {
                "task_id": task["task_id"],
                "status": "blocked",
                "summary": "DEEPSEEK_API_KEY is not configured",
                "changed_files": [],
                "commands_run": [],
                "tests": {"passed": False, "details": f"set DEEPSEEK_API_KEY to enable {self.name}"},
                "risks": ["executor_unavailable"],
                "needs_human_review": True,
            }

        system = (
            f"You are a {self.task_tier} engineering assistant. Handle only tasks assigned "
            "to your tier. Do not claim to run code, "
            "write production data, approve merges, or make high-risk decisions."
        )
        user = _build_prompt(task)
        try:
            content = self.client.chat(system=system, user=user)
        except RuntimeError as exc:
            return {
                "task_id": task["task_id"],
                "status": "failed",
                "summary": f"{self.name} request failed",
                "changed_files": [],
                "commands_run": [f"{self.name}:{self.model}"],
                "tests": {"passed": False, "details": str(exc)},
                "risks": ["deepseek_request_failed"],
                "needs_human_review": True,
            }

        changed_files: list[str] = []
        output_path = task["inputs"].get("output_path")
        if output_path:
            target = Path(task["worktree"]) / str(output_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            changed_files.append(str(output_path).replace("\\", "/"))

        return {
            "task_id": task["task_id"],
            "status": "success",
            "summary": f"{self.name} completed with {self.model}",
            "changed_files": changed_files,
            "commands_run": [f"{self.name}:{self.model}"],
            "tests": {"passed": True, "details": content[:4000]},
            "risks": ["llm_generated_content_requires_review"],
            "needs_human_review": True,
        }


class DeepSeekFlashExecutor(DeepSeekModelExecutor):
    def __init__(self, name: str = "deepseek_flash", client: DeepSeekClient | None = None) -> None:
        super().__init__(
            name=name,
            default_model="deepseek-v4-flash",
            model_env="DEEPSEEK_FLASH_MODEL",
            task_tier="low-risk, simple-task",
            client=client,
        )


class DeepSeekProExecutor(DeepSeekModelExecutor):
    def __init__(self, name: str = "deepseek_pro", client: DeepSeekClient | None = None) -> None:
        super().__init__(
            name=name,
            default_model="deepseek-v4-pro",
            model_env="DEEPSEEK_PRO_MODEL",
            task_tier="mid-tier, quality-sensitive",
            client=client,
        )


class DeepSeekLowExecutor(DeepSeekFlashExecutor):
    def __init__(self, client: DeepSeekClient | None = None) -> None:
        super().__init__(name="deepseek_low", client=client)


def _build_prompt(task: TaskSpec) -> str:
    context = _build_read_only_context(task)
    return (
        f"Task ID: {task['task_id']}\n"
        f"Title: {task['title']}\n"
        f"Role: {task['role']}\n"
        f"Inputs: {task['inputs']}\n"
        f"Success criteria: {task['success_criteria']}\n"
        f"Forbidden files: {task['forbidden_files']}\n"
        f"Read-only context:\n{context}\n"
        "Return concise, practical output in Chinese unless the task asks otherwise."
    )


def _build_read_only_context(
    task: TaskSpec,
    *,
    max_total_chars: int = 32000,
    max_file_chars: int = 8000,
) -> str:
    focus_files = task["inputs"].get("focus_files", [])
    if not isinstance(focus_files, list) or not focus_files:
        return "(no focus files provided)"

    root = Path(task["worktree"]).resolve()
    forbidden = task.get("forbidden_files", [])
    chunks: list[str] = []
    remaining = max_total_chars
    for raw_path in focus_files:
        if not isinstance(raw_path, str):
            continue
        safe_path = raw_path.replace("\\", "/")
        if _matches_forbidden(safe_path, forbidden):
            chunks.append(f"\n--- {safe_path} ---\n(skipped: forbidden file pattern)")
            continue
        target = (root / safe_path).resolve()
        if not _is_relative_to(target, root):
            chunks.append(f"\n--- {safe_path} ---\n(skipped: outside worktree)")
            continue
        if not target.is_file():
            chunks.append(f"\n--- {safe_path} ---\n(skipped: file not found)")
            continue

        try:
            content = target.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            chunks.append(f"\n--- {safe_path} ---\n(skipped: {exc})")
            continue

        excerpt = content[: min(max_file_chars, remaining)]
        chunks.append(f"\n--- {safe_path} ---\n{excerpt}")
        remaining -= len(excerpt)
        if len(content) > len(excerpt):
            chunks.append("\n[truncated]")
        if remaining <= 0:
            chunks.append("\n[context budget exhausted]")
            break
    return "\n".join(chunks)


def _matches_forbidden(path: str, patterns: list[Any]) -> bool:
    return any(isinstance(pattern, str) and fnmatch.fnmatch(path, pattern.replace("\\", "/")) for pattern in patterns)


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True
