from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.planner import load_task_plan, normalize_task_plan


class PlannerTest(unittest.TestCase):
    def test_loads_and_normalizes_task_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "task_plan.json"
            path.write_text(
                json.dumps(
                    {
                        "request_id": "req-1",
                        "user_requirement": "run tests",
                        "tasks": [
                            {
                                "task_id": "t1",
                                "title": "Run",
                                "role": "qa",
                                "executor": "script",
                                "worktree": ".",
                                "allowed_files": [],
                                "forbidden_files": [],
                                "inputs": {},
                                "success_criteria": ["ok"],
                                "commands": ["python --version"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            plan = load_task_plan(path, default_repo_path=temp_dir)

        self.assertEqual(plan["request_id"], "req-1")
        self.assertEqual(plan["tasks"][0]["task_id"], "t1")
        self.assertTrue(Path(plan["tasks"][0]["worktree"]).is_absolute())

    def test_rejects_duplicate_task_ids(self) -> None:
        payload = {
            "tasks": [
                {
                    "task_id": "same",
                    "title": "One",
                    "role": "qa",
                    "executor": "script",
                    "worktree": ".",
                    "allowed_files": [],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": [],
                },
                {
                    "task_id": "same",
                    "title": "Two",
                    "role": "qa",
                    "executor": "script",
                    "worktree": ".",
                    "allowed_files": [],
                    "forbidden_files": [],
                    "inputs": {},
                    "success_criteria": [],
                },
            ]
        }

        with self.assertRaisesRegex(ValueError, "duplicate task_id"):
            normalize_task_plan(payload)


if __name__ == "__main__":
    unittest.main()
