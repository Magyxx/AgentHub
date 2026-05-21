from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestrator.executors.deepseek_exec import (
    DeepSeekFlashExecutor,
    DeepSeekLowExecutor,
    DeepSeekProExecutor,
)
from orchestrator.state import TaskSpec


def task(worktree: str) -> TaskSpec:
    return {
        "task_id": "deepseek-001",
        "title": "生成审查草稿",
        "role": "reviewer",
        "executor": "deepseek_low",
        "worktree": worktree,
        "allowed_files": ["runs/deepseek-001/review.md"],
        "forbidden_files": [".env"],
        "inputs": {"output_path": "runs/deepseek-001/review.md"},
        "success_criteria": ["生成草稿"],
    }


class DeepSeekExecutorTest(unittest.TestCase):
    def test_blocks_when_api_key_is_missing(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            result = DeepSeekLowExecutor().run(task("."))

        self.assertEqual(result["status"], "blocked")
        self.assertIn("executor_unavailable", result["risks"])

    def test_writes_model_output_to_allowed_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            executor = DeepSeekLowExecutor(client=FakeDeepSeekClient())
            result = executor.run(task(temp_dir))
            output = Path(temp_dir) / "runs/deepseek-001/review.md"

            self.assertEqual(result["status"], "success")
            self.assertEqual(result["changed_files"], ["runs/deepseek-001/review.md"])
            self.assertEqual(output.read_text(encoding="utf-8"), "审查草稿")

    def test_focus_files_are_included_as_read_only_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "src").mkdir()
            (root / "src" / "mapping.py").write_text("FIELD_MAP = {'title': '题目'}", encoding="utf-8")
            fake = FakeDeepSeekClient()
            task_spec = task(temp_dir)
            task_spec["inputs"]["focus_files"] = ["src/mapping.py"]

            DeepSeekLowExecutor(client=fake).run(task_spec)

            self.assertIn("--- src/mapping.py ---", fake.last_user)
            self.assertIn("FIELD_MAP", fake.last_user)

    def test_forbidden_focus_files_are_not_read(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ".env").write_text("SECRET=1", encoding="utf-8")
            fake = FakeDeepSeekClient()
            task_spec = task(temp_dir)
            task_spec["inputs"]["focus_files"] = [".env"]

            DeepSeekLowExecutor(client=fake).run(task_spec)

            self.assertIn("skipped: forbidden file pattern", fake.last_user)
            self.assertNotIn("SECRET=1", fake.last_user)

    def test_pro_executor_uses_pro_model_name(self) -> None:
        executor = DeepSeekProExecutor(name="deepseek_pro_2", client=FakeDeepSeekClient())
        self.assertEqual(executor.name, "deepseek_pro_2")
        self.assertEqual(executor.model, "deepseek-v4-pro")

    def test_flash_executor_uses_flash_model_name(self) -> None:
        executor = DeepSeekFlashExecutor(client=FakeDeepSeekClient())
        self.assertEqual(executor.name, "deepseek_flash")
        self.assertEqual(executor.model, "deepseek-v4-flash")


class FakeDeepSeekClient:
    def __init__(self) -> None:
        self.last_user = ""

    def chat(self, *, system: str, user: str) -> str:
        self.last_user = user
        return "审查草稿"


if __name__ == "__main__":
    unittest.main()
