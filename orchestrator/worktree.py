from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GitWorktreeManager:
    repo_path: Path
    worktrees_dir: Path
    branch_prefix: str = "codex/"

    def __init__(
        self,
        repo_path: str | Path,
        worktrees_dir: str | Path = "worktrees",
        branch_prefix: str = "codex/",
    ) -> None:
        self.repo_path = Path(repo_path).resolve()
        self.worktrees_dir = Path(worktrees_dir).resolve()
        self.branch_prefix = branch_prefix

    def is_available(self) -> bool:
        return shutil.which("git") is not None and (self.repo_path / ".git").exists()

    def create_task_worktree(self, task_id: str, base_branch: str = "main") -> dict:
        if not self.is_available():
            return {"ok": False, "error": "git is unavailable or repo is not initialized"}
        self.worktrees_dir.mkdir(parents=True, exist_ok=True)
        branch = f"{self.branch_prefix}{task_id}"
        target = self.worktrees_dir / task_id
        command = ["git", "worktree", "add", "-b", branch, str(target), base_branch]
        completed = self._run(command)
        return {
            "ok": completed.returncode == 0,
            "branch": branch,
            "worktree": str(target),
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }

    def changed_files(self, worktree: str | Path) -> list[str]:
        if shutil.which("git") is None:
            return []
        worktree_path = Path(worktree)
        if not (worktree_path / ".git").exists():
            return []
        completed = self._run(["git", "status", "--porcelain"], cwd=worktree_path)
        if completed.returncode != 0:
            return []
        changed: list[str] = []
        for line in completed.stdout.splitlines():
            if not line.strip():
                continue
            path = line[3:].strip()
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            changed.append(path.replace("\\", "/"))
        return changed

    def diff(self, worktree: str | Path) -> str:
        completed = self._run(["git", "diff"], cwd=Path(worktree))
        return completed.stdout if completed.returncode == 0 else completed.stderr

    def merge_branch(self, branch: str, target_branch: str = "main") -> dict:
        checkout = self._run(["git", "checkout", target_branch])
        if checkout.returncode != 0:
            return {"ok": False, "step": "checkout", "stderr": checkout.stderr}
        merge = self._run(["git", "merge", "--no-ff", branch])
        return {
            "ok": merge.returncode == 0,
            "step": "merge",
            "stdout": merge.stdout,
            "stderr": merge.stderr,
        }

    def _run(
        self,
        command: list[str],
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            cwd=cwd or self.repo_path,
            capture_output=True,
            text=True,
            timeout=600,
        )
