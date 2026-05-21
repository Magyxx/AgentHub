from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.evolution_ledger import EvolutionLedgerBuilder, apply_user_candidate_decisions, validate_ledger


class EvolutionLedgerTests(unittest.TestCase):
    def test_build_writes_ledger_and_adoption_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            backlog = root / "runs" / "pro_agents" / "architecture_backlog.jsonl"
            backlog.parent.mkdir(parents=True)
            backlog.write_text(
                json.dumps(
                    {
                        "backlog_id": "arch-backlog-test-001",
                        "source_artifact_id": "real-web-self-upgrade-001-candidate-001",
                        "source_agent_id": "architecture_self_upgrade_scout",
                        "project_id": "control_layer",
                        "title": "Agent session audit 标准化",
                        "summary": "audit",
                        "status": "pending_user_review",
                        "danger_level": "medium",
                        "approval_required": True,
                        "codex_decision": "partially_accepted",
                        "user_decision": "pending",
                        "next_action": "user_review",
                        "created_at": "2026-05-21T00:00:00+08:00",
                        "status_history": ["pending_codex_evaluation", "codex_evaluated", "pending_user_review"],
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            real_web = root / "runs" / "real-web-self-upgrade-001"
            real_web.mkdir(parents=True)
            (real_web / "codex_evaluation.json").write_text(
                json.dumps({"decision": "partially_accept", "risk_level": "medium", "requires_user_approval": True}),
                encoding="utf-8",
            )
            (real_web / "backlog_candidate.json").write_text(
                json.dumps(
                    {
                        "candidates": [
                            {
                                "candidate_id": "real-web-self-upgrade-001-candidate-001",
                                "title": "Agent session audit 标准化",
                                "summary": "audit",
                                "risk_level": "medium",
                                "requires_user_approval": True,
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            builder = EvolutionLedgerBuilder(root=root, run_dir=root / "runs" / "evolution-ledger-001")
            ledger = builder.write_reports()

            self.assertTrue((root / "runs" / "evolution-ledger-001" / "evolution_ledger.json").exists())
            self.assertTrue((root / "runs" / "evolution-ledger-001" / "adoption_records.jsonl").exists())
            self.assertTrue(builder.validate()["ok"])
            self.assertGreater(len(ledger["entries"]), 0)

    def test_validate_rejects_implementation_without_task_plan(self) -> None:
        ledger = {
            "entries": [
                {
                    "entry_id": "impl-1",
                    "source_type": "implementation",
                    "parent_entry_ids": [],
                }
            ]
        }

        result = validate_ledger(ledger)

        self.assertFalse(result["ok"])
        self.assertIn("implementation must trace to task_plan", result["errors"][0])

    def test_review_candidates_applies_explicit_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "runs" / "evolution-ledger-001"
            run_dir.mkdir(parents=True)
            (run_dir / "adoption_records.jsonl").write_text("", encoding="utf-8")
            (run_dir / "evolution_ledger.json").write_text(
                json.dumps(
                    {
                        "entries": [
                            {
                                "entry_id": "backlog-arch-backlog-20260521-003",
                                "source_type": "backlog",
                                "source_ref": "arch-backlog-20260521-003",
                                "status": "accepted_to_backlog",
                                "decision": "pending",
                                "user_decision": "pending",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            result = apply_user_candidate_decisions(
                run_dir=run_dir,
                decisions={
                    "agent_session_audit_standardization": "accept_to_backlog",
                    "project_tool_allowlist_registry": "accept_to_backlog",
                    "agent_activity_workbench_card": "defer",
                    "governance_policy_views": "defer",
                    "daily_research_source_evidence_quality_gate": "accept_to_backlog",
                },
            )

            self.assertTrue(result["ok"])
            self.assertTrue((run_dir / "user_candidate_review.md").exists())
            self.assertTrue((run_dir / "adoption_records.updated.jsonl").exists())
            updated = json.loads((run_dir / "evolution_ledger.updated.json").read_text(encoding="utf-8"))
            entry = updated["entries"][0]
            self.assertEqual("deferred", entry["status"])
            self.assertEqual("deferred", entry["user_decision"])


if __name__ == "__main__":
    unittest.main()
