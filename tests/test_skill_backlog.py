from __future__ import annotations

import unittest

from orchestrator.skill_backlog import load_skill_backlog, validate_skill_backlog


class SkillBacklogTests(unittest.TestCase):
    def test_karpathy_candidate_is_backlogged_without_install_or_enable(self) -> None:
        records = load_skill_backlog()
        record_by_skill = {record.candidate_skill_id: record for record in records}

        self.assertIn("karpathy-coding-discipline", record_by_skill)
        record = record_by_skill["karpathy-coding-discipline"]
        self.assertEqual("andrej-karpathy-skills", record.source_name)
        self.assertEqual("not_installed", record.install_status)
        self.assertEqual("not_enabled", record.enable_status)
        self.assertTrue(record.approval_required)
        self.assertEqual("control_layer", record.project_id)

    def test_skill_backlog_validates_candidate_safety(self) -> None:
        result = validate_skill_backlog()

        self.assertTrue(result["ok"], result["violations"])
        self.assertGreaterEqual(result["record_count"], 1)


if __name__ == "__main__":
    unittest.main()
