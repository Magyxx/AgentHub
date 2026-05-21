from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.proposals import (
    create_backlog_proposal,
    create_codex_evaluation,
    create_research_artifact,
    decide_proposal,
    load_proposal,
    proposal_allows_task_plan,
    require_approved_for_task_plan,
    save_proposal,
)


class ProposalPipelineTests(unittest.TestCase):
    def test_artifact_to_proposal_requires_user_approval_for_task_plan(self) -> None:
        artifact = create_research_artifact(
            agent_id="architecture_self_upgrade_scout",
            title="Hook engine research",
            content="Use hooks as governance middleware.",
            source_summary="Public docs and local architecture report.",
            evidence_level="secondary",
        )
        evaluation = create_codex_evaluation(
            source_artifact_id=artifact["artifact_id"],
            decision="candidate",
            rationale="Useful, but should be introduced behind a small interface.",
            risks=["scope creep"],
        )
        proposal = create_backlog_proposal(
            source_artifact_id=artifact["artifact_id"],
            codex_evaluation=evaluation,
            title="Add HookEngine",
            summary="Add a small hook bus before wiring it into tools.",
        )

        self.assertFalse(proposal_allows_task_plan(proposal))
        with self.assertRaises(PermissionError):
            require_approved_for_task_plan(proposal)

        approved = decide_proposal(proposal, "approved")
        self.assertTrue(proposal_allows_task_plan(approved))
        require_approved_for_task_plan(approved)

    def test_proposal_source_must_match_evaluation(self) -> None:
        evaluation = create_codex_evaluation(
            source_artifact_id="artifact-a",
            decision="adopt",
            rationale="Good fit.",
        )

        with self.assertRaisesRegex(ValueError, "must match"):
            create_backlog_proposal(
                source_artifact_id="artifact-b",
                codex_evaluation=evaluation,
                title="Mismatch",
                summary="Should fail.",
            )

    def test_save_and_load_proposal(self) -> None:
        evaluation = create_codex_evaluation(
            source_artifact_id="artifact-1",
            decision="defer",
            rationale="Needs more evidence.",
        )
        proposal = create_backlog_proposal(
            source_artifact_id="artifact-1",
            codex_evaluation=evaluation,
            title="Deferred item",
            summary="Keep in backlog.",
        )

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proposal.json"
            save_proposal(proposal, path)
            loaded = load_proposal(path)

        self.assertEqual(proposal["proposal_id"], loaded["proposal_id"])


if __name__ == "__main__":
    unittest.main()
