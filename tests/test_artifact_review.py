from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.artifact_review import ArtifactReviewService
from orchestrator.pro_agents import ProAgentService


class ArtifactReviewTests(unittest.TestCase):
    def test_list_show_and_create_backlog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "pro_agents.db"
            backlog = Path(tmp) / "architecture_backlog.jsonl"
            pro = ProAgentService(repo_root=tmp, db_path=db, load_env=False, enable_deepseek=False)
            artifact_id = pro.store.save_artifact(
                "architecture_self_upgrade_scout",
                "Artifact 浏览能力",
                "为长期 Pro artifact 提供列表、详情和审核入口。",
            )
            review = ArtifactReviewService(pro_db_path=db, backlog_path=backlog)

            artifacts = review.list_artifacts()
            pending = review.list_pending_review()
            detail = review.get_artifact_detail(artifact_id)
            record = review.create_backlog_from_artifact(artifact_id)
            after = review.get_artifact_detail(artifact_id)
            validation = review.validate()

        self.assertEqual(artifact_id, artifacts[0]["artifact_id"])
        self.assertEqual(artifact_id, pending[0]["artifact_id"])
        self.assertEqual("not_in_backlog", detail["backlog_status"])  # type: ignore[index]
        self.assertEqual("pending_codex_evaluation", record["status"])
        self.assertTrue(after["in_backlog"])  # type: ignore[index]
        self.assertTrue(validation["ok"])

    def test_ai_breakthrough_is_learning_material_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "pro_agents.db"
            pro = ProAgentService(repo_root=tmp, db_path=db, load_env=False, enable_deepseek=False)
            artifact_id = pro.store.save_artifact(
                "ai_breakthrough_scout",
                "AI 技术突破每日学习文档",
                "学习材料，不进入实现计划。",
            )
            review = ArtifactReviewService(pro_db_path=db, backlog_path=Path(tmp) / "backlog.jsonl")

            detail = review.get_artifact_detail(artifact_id)

        self.assertEqual("learning_material", detail["review_status"])  # type: ignore[index]
        self.assertEqual("deferred", detail["backlog_status"])  # type: ignore[index]
        self.assertEqual("deferred", detail["user_decision"])  # type: ignore[index]


if __name__ == "__main__":
    unittest.main()
