from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestrator.worktree import GitWorktreeManager


class GitWorktreeManagerTest(unittest.TestCase):
    def test_unavailable_without_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = GitWorktreeManager(Path(temp_dir))
            self.assertFalse(manager.is_available())
            result = manager.create_task_worktree("task-1")
            self.assertFalse(result["ok"])

    def test_parses_git_status_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ".git").write_text("gitdir: fake", encoding="utf-8")
            manager = GitWorktreeManager(root)

            with patch("shutil.which", return_value="git"):
                with patch.object(manager, "_run") as run:
                    run.return_value.returncode = 0
                    run.return_value.stdout = " M src/a.py\n?? src/b.py\nR  old.py -> src/c.py\n"
                    files = manager.changed_files(root)

            self.assertEqual(files, ["src/a.py", "src/b.py", "src/c.py"])


if __name__ == "__main__":
    unittest.main()
