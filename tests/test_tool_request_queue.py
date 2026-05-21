from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_request_queue import ToolRequestQueue, import_existing_requests


class ToolRequestQueueTests(unittest.TestCase):
    def test_upsert_list_pending_and_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "pending-1",
                    "source_id": "github_repo_read",
                    "request_type": "repo_read_request",
                    "purpose": "read repo",
                    "auth_status": "unknown",
                    "decision_state": "pending",
                    "required_user_inputs": ["target_repo"],
                }
            )
            queue.upsert(
                {
                    "tool_request_id": "blocked-1",
                    "source_id": "github_public_search",
                    "request_type": "real_tool_request",
                    "purpose": "search",
                    "auth_status": "expired",
                    "decision_state": "blocked",
                }
            )

            self.assertEqual(2, len(queue.list()))
            self.assertEqual(1, len(queue.pending()))
            self.assertTrue(queue.validate()["ok"])

    def test_approve_once_requires_inputs_and_healthy_auth(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "repo",
                    "source_id": "github_repo_read",
                    "request_type": "repo_read_request",
                    "purpose": "read repo",
                    "auth_status": "unknown",
                    "decision_state": "pending",
                    "required_user_inputs": ["target_repo"],
                }
            )

            with self.assertRaises(PermissionError):
                queue.decide("repo", "approve_once", reason="not enough input")

    def test_approved_once_can_be_consumed_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "ok",
                    "source_id": "manual_source",
                    "request_type": "real_tool_request",
                    "purpose": "manual",
                    "auth_status": "healthy",
                    "decision_state": "pending",
                    "required_user_inputs": [],
                }
            )

            queue.decide("ok", "approve_once", reason="one time")
            self.assertTrue(queue.can_execute("ok")["allowed"])
            queue.consume_once("ok")
            self.assertFalse(queue.can_execute("ok")["allowed"])

    def test_import_existing_requests_handles_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")

            imported = import_existing_requests(queue)

            self.assertGreaterEqual(len(imported), 0)


if __name__ == "__main__":
    unittest.main()
