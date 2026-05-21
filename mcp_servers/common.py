from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[..., dict]
    high_risk: bool = False


class StdioCapabilityServer:
    """Small JSON-RPC stdio wrapper compatible with local MCP-style tool calls."""

    def __init__(
        self,
        *,
        name: str,
        tools: list[ToolSpec],
        audit_path: str | Path = "runs/mcp_audit.jsonl",
    ) -> None:
        self.name = name
        self.tools = {tool.name: tool for tool in tools}
        self.audit = AuditLogger(audit_path)

    def handle(self, request: dict[str, Any]) -> dict[str, Any]:
        request_id = request.get("id")
        method = request.get("method")
        params = request.get("params") or {}
        try:
            if method == "initialize":
                result = {
                    "server": self.name,
                    "capabilities": {"tools": True},
                }
            elif method == "tools/list":
                result = {
                    "tools": [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "inputSchema": tool.input_schema,
                            "highRisk": tool.high_risk,
                        }
                        for tool in self.tools.values()
                    ]
                }
            elif method == "tools/call":
                result = self._call_tool(params)
            else:
                return _error(request_id, -32601, f"unknown method: {method}")
            return {"jsonrpc": "2.0", "id": request_id, "result": result}
        except Exception as exc:  # noqa: BLE001 - boundary should serialize errors
            return _error(request_id, -32000, str(exc))

    def run(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
                response = self.handle(request)
            except json.JSONDecodeError as exc:
                response = _error(None, -32700, str(exc))
            print(json.dumps(response, ensure_ascii=False), flush=True)

    def _call_tool(self, params: dict[str, Any]) -> dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name not in self.tools:
            raise ValueError(f"unknown tool: {name}")
        tool = self.tools[name]
        validate_arguments(tool.input_schema, arguments)
        self.audit.record(
            request_id=arguments.get("request_id", "mcp-local"),
            event_type="mcp_tool_call",
            actor=self.name,
            payload={"tool": name, "arguments": redact(arguments), "high_risk": tool.high_risk},
        )
        return tool.handler(**arguments)


def validate_arguments(schema: dict[str, Any], arguments: dict[str, Any]) -> None:
    if schema.get("additionalProperties") is False:
        allowed = set(schema.get("properties", {}))
        extra = sorted(set(arguments) - allowed)
        if extra:
            raise ValueError(f"unexpected arguments: {extra}")
    for required in schema.get("required", []):
        if required not in arguments:
            raise ValueError(f"missing required argument: {required}")
    for name, value in arguments.items():
        expected = schema.get("properties", {}).get(name, {}).get("type")
        if expected and not _matches_type(value, expected):
            raise ValueError(f"argument {name} must be {expected}")


def redact(arguments: dict[str, Any]) -> dict[str, Any]:
    redacted = {}
    for key, value in arguments.items():
        if any(token in key.lower() for token in ("token", "secret", "password")):
            redacted[key] = "<redacted>"
        else:
            redacted[key] = value
    return redacted


def _matches_type(value: Any, expected: str) -> bool:
    mapping = {
        "string": str,
        "object": dict,
        "array": list,
        "boolean": bool,
        "integer": int,
        "number": (int, float),
    }
    typ = mapping.get(expected)
    return True if typ is None else isinstance(value, typ)


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}
