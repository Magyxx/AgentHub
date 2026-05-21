from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mcp_servers.common import StdioCapabilityServer, ToolSpec
from mcp_servers.feishu.server import submit_approved_records_to_main_table


class McpCommonTest(unittest.TestCase):
    def test_lists_and_calls_tool_with_schema_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            server = StdioCapabilityServer(
                name="test",
                audit_path=Path(temp_dir) / "audit.jsonl",
                tools=[
                    ToolSpec(
                        name="echo",
                        description="echo",
                        input_schema={
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["value"],
                            "properties": {"value": {"type": "string"}},
                        },
                        handler=lambda value: {"value": value},
                    )
                ],
            )
            response = server.handle(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "echo", "arguments": {"value": "ok"}},
                }
            )

        self.assertEqual(response["result"], {"value": "ok"})

    def test_rejects_extra_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            server = StdioCapabilityServer(
                name="test",
                audit_path=Path(temp_dir) / "audit.jsonl",
                tools=[
                    ToolSpec(
                        name="echo",
                        description="echo",
                        input_schema={
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {},
                        },
                        handler=lambda: {"ok": True},
                    )
                ],
            )
            response = server.handle(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "echo", "arguments": {"extra": "no"}},
                }
            )
        self.assertIn("error", response)

    def test_feishu_submit_requires_approval(self) -> None:
        payload = {
            "来源渠道": "微信",
            "原始单号": "A-1",
            "公司名称": "测试公司",
            "产品名称": "测试产品",
            "数量（吨）": 1,
            "解析状态": "success",
            "审核状态": "通过",
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            response = submit_approved_records_to_main_table(
                [payload],
                request_id="req-test",
                approval_db_path=str(Path(temp_dir) / "approvals.db"),
            )

        self.assertTrue(response["approval_required"])
        self.assertEqual(response["submitted"], 0)


if __name__ == "__main__":
    unittest.main()
