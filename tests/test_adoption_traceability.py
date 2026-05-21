from __future__ import annotations

import unittest

from orchestrator.evolution_ledger import validate_ledger


class AdoptionTraceabilityTests(unittest.TestCase):
    def test_task_plan_requires_user_approval(self) -> None:
        ledger = {
            "entries": [
                {
                    "entry_id": "task-plan-1",
                    "source_type": "task_plan",
                    "parent_entry_ids": [],
                    "user_decision": "pending",
                    "status": "approved",
                }
            ]
        }

        result = validate_ledger(ledger)

        self.assertFalse(result["ok"])
        self.assertIn("task_plan requires user approval", result["errors"][0])

    def test_daily_research_cannot_directly_parent_task_plan(self) -> None:
        ledger = {
            "entries": [
                {
                    "entry_id": "artifact-1",
                    "source_type": "daily_research",
                    "parent_entry_ids": [],
                    "status": "observed",
                },
                {
                    "entry_id": "task-plan-1",
                    "source_type": "task_plan",
                    "parent_entry_ids": ["artifact-1"],
                    "user_decision": "approved",
                    "status": "approved",
                },
            ]
        }

        result = validate_ledger(ledger)

        self.assertFalse(result["ok"])
        self.assertTrue(any("daily research artifact cannot directly become task_plan" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
