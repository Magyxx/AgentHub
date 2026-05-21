from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_observability import ToolObservabilityStore


class ToolObservabilityTests(unittest.TestCase):
    def test_summary_tracks_success_ask_and_cost(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ToolObservabilityStore(Path(tmp) / "tool_calls.jsonl")
            store.record(
                {
                    "tool_name": "github_search",
                    "agent_id": "architecture_self_upgrade_scout",
                    "mode": "dry_run",
                    "status": "success",
                    "permission_decision": "allow",
                    "result_count": 1,
                    "duration_ms": 10,
                    "estimated_cost": 0.0,
                }
            )
            store.record(
                {
                    "tool_name": "web_search",
                    "agent_id": "ai_breakthrough_scout",
                    "mode": "real_tool",
                    "status": "ask",
                    "permission_decision": "ask",
                    "result_count": 0,
                    "duration_ms": 2,
                    "estimated_cost": 0.0,
                }
            )

            summary = store.summary()

            self.assertEqual(2, summary["tool_call_count"])
            self.assertEqual(1, summary["ask_count"])
            self.assertTrue(store.validate()["ok"])

    def test_failed_call_requires_failure_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ToolObservabilityStore(Path(tmp) / "tool_calls.jsonl")
            store.record(
                {
                    "tool_name": "web_search",
                    "mode": "fixture",
                    "status": "failed",
                    "permission_decision": "allow",
                }
            )

            self.assertFalse(store.validate()["ok"])


if __name__ == "__main__":
    unittest.main()
