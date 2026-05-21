from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_request_queue import ToolRequestQueue


class ToolRequestDecisionPolicyTests(unittest.TestCase):
    def test_non_executable_states_are_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            for state in ("pending", "rejected", "deferred", "expired", "blocked"):
                queue.upsert(
                    {
                        "tool_request_id": state,
                        "source_id": "manual_source",
                        "request_type": "real_tool_request",
                        "purpose": state,
                        "auth_status": "healthy",
                        "decision_state": state,
                    }
                )

            for state in ("pending", "rejected", "deferred", "expired", "blocked"):
                self.assertFalse(queue.can_execute(state)["allowed"])

    def test_expired_auth_cannot_be_approved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "expired",
                    "source_id": "github_public_search",
                    "request_type": "real_tool_request",
                    "purpose": "search",
                    "auth_status": "expired",
                    "decision_state": "pending",
                }
            )

            with self.assertRaises(PermissionError):
                queue.decide("expired", "approve_once", reason="no")

    def test_reject_and_defer_do_not_execute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queue = ToolRequestQueue(Path(tmp) / "tool_requests.jsonl")
            queue.upsert(
                {
                    "tool_request_id": "x",
                    "source_id": "manual_source",
                    "request_type": "real_tool_request",
                    "purpose": "manual",
                    "auth_status": "healthy",
                    "decision_state": "pending",
                }
            )

            queue.decide("x", "defer", reason="later")
            self.assertFalse(queue.can_execute("x")["allowed"])
            queue.decide("x", "reject", reason="no")
            self.assertFalse(queue.can_execute("x")["allowed"])


if __name__ == "__main__":
    unittest.main()
