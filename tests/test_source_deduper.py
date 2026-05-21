from __future__ import annotations

import unittest

from orchestrator.source_deduper import dedup_sources, score_source, validate


class SourceDeduperTests(unittest.TestCase):
    def test_dry_run_never_exceeds_low_evidence(self) -> None:
        scored = score_source(
            {
                "source_ref": "https://docs.example.com",
                "mode": "dry_run",
                "claims": ["claim"],
            }
        )

        self.assertEqual("low", scored["evidence_level"])
        self.assertTrue(scored["unsupported_claims"])

    def test_community_source_is_not_high_evidence_alone(self) -> None:
        scored = score_source(
            {
                "source_ref": "https://news.ycombinator.com/item?id=1",
                "mode": "real_tool",
            }
        )

        self.assertNotEqual("high", scored["evidence_level"])
        self.assertTrue(scored["requires_human_review"])

    def test_dedup_groups_duplicate_sources(self) -> None:
        rows = [
            {"source_ref": "https://github.com/openai/example", "mode": "fixture"},
            {"source_ref": "https://github.com/openai/example/", "mode": "fixture"},
        ]

        self.assertEqual(1, len(dedup_sources(rows)))
        self.assertTrue(validate()["ok"])


if __name__ == "__main__":
    unittest.main()
