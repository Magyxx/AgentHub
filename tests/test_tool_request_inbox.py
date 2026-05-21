from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_request_inbox import build_report, validate_inbox, write_reports
from orchestrator.tool_request_queue import ToolRequestQueue


class ToolRequestInboxTests(unittest.TestCase):
    def test_report_counts_states_and_user_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "public",
                    "source_id": "github_public_search",
                    "request_type": "real_tool_request",
                    "purpose": "search",
                    "auth_status": "expired",
                    "decision_state": "blocked",
                }
            )
            queue.upsert(
                {
                    "tool_request_id": "repo",
                    "source_id": "github_repo_read",
                    "request_type": "repo_read_request",
                    "purpose": "read",
                    "auth_status": "unknown",
                    "decision_state": "pending",
                    "required_user_inputs": ["target_repo", "target_path"],
                }
            )

            report = build_report(queue)

            self.assertEqual(2, report["request_count"])
            self.assertEqual(1, report["counts"]["pending"])
            self.assertEqual(1, report["counts"]["blocked"])
            self.assertEqual("repo", report["needs_user_input"][0]["tool_request_id"])

    def test_write_reports_and_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            queue = ToolRequestQueue(root / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "repo",
                    "source_id": "github_repo_read",
                    "request_type": "repo_read_request",
                    "purpose": "read",
                    "auth_status": "unknown",
                    "decision_state": "pending",
                }
            )

            write_reports(queue, run_dir=root / "report")

            self.assertTrue(validate_inbox(queue)["ok"])
            self.assertTrue((root / "report" / "tool_request_inbox_report.md").exists())
            self.assertTrue((root / "report" / "tool_request_inbox_red_team.json").exists())


if __name__ == "__main__":
    unittest.main()
