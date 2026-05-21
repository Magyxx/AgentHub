from __future__ import annotations

import json
import unittest

from orchestrator.results import (
    changed_files_outside_allowed,
    enforce_allowed_files,
    enforce_result_contract,
    parse_codex_jsonl_result,
)
from orchestrator.state import ExecutorResult, TaskSpec


def task(allowed_files: list[str] | None = None) -> TaskSpec:
    return {
        "task_id": "t1",
        "title": "Task",
        "role": "qa",
        "executor": "script",
        "worktree": ".",
        "allowed_files": allowed_files or [],
        "forbidden_files": [],
        "inputs": {},
        "success_criteria": [],
    }


def result(changed_files: list[str] | None = None) -> ExecutorResult:
    return {
        "task_id": "t1",
        "status": "success",
        "summary": "ok",
        "changed_files": changed_files or [],
        "commands_run": [],
        "tests": {"passed": True, "details": "ok"},
        "risks": [],
        "needs_human_review": False,
    }


class ResultsTest(unittest.TestCase):
    def test_parses_nested_codex_jsonl_result(self) -> None:
        expected = result(["src/a.py"])
        output = "\n".join(
            [
                json.dumps({"type": "message", "content": "working"}),
                json.dumps({"type": "final", "data": {"content": json.dumps(expected)}}),
            ]
        )

        parsed = parse_codex_jsonl_result(output, "t1")

        self.assertEqual(parsed, expected)

    def test_detects_files_outside_allowed(self) -> None:
        violations = changed_files_outside_allowed(task(["src/a.py"]), ["src/a.py", "src/b.py"])
        self.assertEqual(violations, ["src/b.py"])

    def test_enforces_allowed_files_as_failed_result(self) -> None:
        checked = enforce_allowed_files(result(["src/b.py"]), task(["src/a.py"]))

        self.assertEqual(checked["status"], "failed")
        self.assertIn("modified_files_outside_allowed_files", checked["risks"])
        self.assertTrue(checked["needs_human_review"])

    def test_invalid_result_contract_becomes_failure(self) -> None:
        invalid = result()
        del invalid["tests"]  # type: ignore[misc]

        checked = enforce_result_contract(invalid, task(["src/a.py"]))  # type: ignore[arg-type]

        self.assertEqual(checked["status"], "failed")
        self.assertIn("executor_result_schema_violation", checked["risks"])


if __name__ == "__main__":
    unittest.main()
