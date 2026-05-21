from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.tool_result_cache import ToolResultCache


class ToolResultCacheTests(unittest.TestCase):
    def test_dry_run_cache_is_low_evidence_and_reusable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = ToolResultCache(Path(tmp))
            record = cache.put(
                tool_name="github_search",
                query={"q": "agent orchestration"},
                mode="dry_run",
                summary="dry-run only",
                evidence_level="low",
            )

            found = cache.find(tool_name="github_search", query={"q": "agent orchestration"})

            self.assertEqual("low", record["evidence_level"])
            self.assertIsNotNone(found)
            self.assertTrue(found["reused_cache"])
            self.assertTrue(cache.validate()["ok"])

    def test_rejects_dry_run_high_evidence_and_secret_like_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = ToolResultCache(Path(tmp))

            with self.assertRaises(ValueError):
                cache.put(
                    tool_name="web_search",
                    query={"q": "anything"},
                    mode="dry_run",
                    summary="not allowed",
                    evidence_level="high",
                )
            with self.assertRaises(ValueError):
                cache.put(
                    tool_name="web_search",
                    query={"token": "secret"},
                    mode="fixture",
                    summary="token=secret",
                    evidence_level="medium",
                )

    def test_failed_calls_keep_failure_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = ToolResultCache(Path(tmp))
            record = cache.put(
                tool_name="web_search",
                query={"q": "ai"},
                mode="fixture",
                summary="failed fixture",
                failure_reason="fixture unavailable",
                evidence_level="medium",
            )

            self.assertEqual("fixture unavailable", record["failure_reason"])
            self.assertTrue(cache.validate()["ok"])


if __name__ == "__main__":
    unittest.main()
