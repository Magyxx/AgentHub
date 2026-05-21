from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.architecture_backlog import ArchitectureBacklogStore


class ArchitectureBacklogTests(unittest.TestCase):
    def test_add_list_and_update_backlog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ArchitectureBacklogStore(Path(tmp) / "backlog.jsonl")
            record = store.add_from_artifact(
                {
                    "artifact_id": "architecture_self_upgrade_scout-1",
                    "agent_id": "architecture_self_upgrade_scout",
                    "title": "Permission tool approval upgrade",
                    "content": "Improve permission, tool and approval flow.",
                }
            )

            self.assertEqual("pending_codex_evaluation", record["status"])
            self.assertEqual("high", record["danger_level"])
            self.assertTrue(record["approval_required"])
            self.assertEqual(1, len(store.list()))

            evaluated = store.set_status(record["backlog_id"], "codex_evaluated")
            self.assertEqual("codex_evaluated", evaluated["status"])
            self.assertEqual("accepted", evaluated["codex_decision"])
            self.assertTrue(store.validate()["ok"])

    def test_high_danger_must_require_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ArchitectureBacklogStore(Path(tmp) / "backlog.jsonl")

            with self.assertRaisesRegex(ValueError, "must require approval"):
                store.append(
                    {
                        "backlog_id": "bad",
                        "source_artifact_id": "artifact",
                        "status": "pending_codex_evaluation",
                        "danger_level": "high",
                        "approval_required": False,
                    }
                )

    def test_cannot_convert_to_task_plan_without_evaluation_and_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ArchitectureBacklogStore(Path(tmp) / "backlog.jsonl")
            record = store.add_from_artifact(
                {
                    "artifact_id": "architecture_self_upgrade_scout-1",
                    "agent_id": "architecture_self_upgrade_scout",
                    "title": "Artifact review",
                    "content": "Add artifact review hub.",
                }
            )

            with self.assertRaises(PermissionError):
                store.set_status(record["backlog_id"], "converted_to_task_plan")

            store.set_status(record["backlog_id"], "codex_evaluated")
            store.set_status(record["backlog_id"], "pending_user_review")
            store.set_status(record["backlog_id"], "accepted")
            converted = store.set_status(record["backlog_id"], "converted_to_task_plan")

        self.assertEqual("converted_to_task_plan", converted["status"])

    def test_ai_breakthrough_defaults_to_deferred_learning_material(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ArchitectureBacklogStore(Path(tmp) / "backlog.jsonl")
            record = store.add_from_artifact(
                {
                    "artifact_id": "ai_breakthrough_scout-1",
                    "agent_id": "ai_breakthrough_scout",
                    "title": "AI learning document",
                    "content": "Learning material only.",
                },
                project_id="learning_material",
            )

        self.assertEqual("deferred", record["status"])
        self.assertEqual("low", record["danger_level"])
        self.assertFalse(record["approval_required"])


if __name__ == "__main__":
    unittest.main()
