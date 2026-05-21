from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.connector_auth_health import ConnectorAuthHealthGate, generate_reports


class ConnectorAuthHealthTests(unittest.TestCase):
    def test_token_expired_denies_real_tool(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            evidence = Path(tmp) / "tool_result.json"
            evidence.write_text(
                json.dumps(
                    {
                        "tool_name": "github_search",
                        "status": "failed",
                        "raw_error": {"status": 401, "code": "token_expired"},
                        "failure_reason": "token expired",
                    }
                ),
                encoding="utf-8",
            )
            gate = ConnectorAuthHealthGate(evidence)

            result = gate.check_tool("github_public_search", mode="real_tool")

            self.assertEqual("unhealthy", result["status"])
            self.assertEqual("expired", result["auth_status"])
            self.assertEqual("deny", result["decision"])
            self.assertFalse(result["can_execute_real_tool"])

    def test_real_tool_request_remains_allowed_without_auth(self) -> None:
        gate = ConnectorAuthHealthGate()

        result = gate.check_tool("github_repo_read", mode="real_tool_request")

        self.assertEqual("allow", result["decision"])
        self.assertFalse(result["can_execute_real_tool"])

    def test_report_generation_blocks_expired_github_connector(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root / "tool_result.json"
            evidence.write_text(
                json.dumps(
                    {
                        "tool_name": "github_search",
                        "status": "failed",
                        "raw_error": {"status": 401, "code": "token_expired"},
                        "failure_reason": "GitHub connector authentication token expired",
                    }
                ),
                encoding="utf-8",
            )

            report = generate_reports(
                run_dir=root / "run",
                evidence_path=evidence,
                tool_name="github_public_search",
            )

            self.assertFalse(report["real_tool_allowed_now"])
            self.assertEqual("deny", report["health"]["decision"])
            self.assertTrue((root / "run" / "connector_auth_health_report.json").exists())
            self.assertTrue((root / "run" / "audit.jsonl").exists())

    def test_validate(self) -> None:
        self.assertTrue(ConnectorAuthHealthGate().validate()["ok"])


if __name__ == "__main__":
    unittest.main()
