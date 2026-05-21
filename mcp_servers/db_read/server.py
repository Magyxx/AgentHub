from __future__ import annotations

import sqlite3
from pathlib import Path

from mcp_servers.common import StdioCapabilityServer, ToolSpec


def describe_schema(db_path: str) -> dict:
    path = _require_db(db_path)
    with sqlite3.connect(path) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        schema = {}
        for (table,) in tables:
            schema[table] = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {"db_path": str(path), "schema": schema}


def select_sample(db_path: str, table: str, limit: int = 5) -> dict:
    path = _require_db(db_path)
    _validate_identifier(table)
    safe_limit = max(1, min(limit, 50))
    with sqlite3.connect(path) as conn:
        rows = conn.execute(f"SELECT * FROM {table} LIMIT ?", (safe_limit,)).fetchall()
    return {"table": table, "rows": rows}


def explain_query(db_path: str, query: str) -> dict:
    if not query.lstrip().lower().startswith("select"):
        return {"ok": False, "error": "db_read only accepts SELECT queries"}
    path = _require_db(db_path)
    with sqlite3.connect(path) as conn:
        plan = conn.execute(f"EXPLAIN QUERY PLAN {query}").fetchall()
    return {"ok": True, "plan": plan}


def validate_mapping(required_fields: list[str], mapping: dict[str, str]) -> dict:
    missing = [field for field in required_fields if field not in mapping or not mapping[field]]
    return {"ok": not missing, "missing": missing}


def _require_db(db_path: str) -> Path:
    path = Path(db_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"database not found: {path}")
    return path


def _validate_identifier(identifier: str) -> None:
    if not identifier.replace("_", "").isalnum() or identifier[0].isdigit():
        raise ValueError(f"unsafe SQL identifier: {identifier}")


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="describe_schema",
            description="Describe SQLite database schema.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["db_path"],
                "properties": {"db_path": {"type": "string"}},
            },
            handler=describe_schema,
        ),
        ToolSpec(
            name="select_sample",
            description="Select a limited sample from a table.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["db_path", "table"],
                "properties": {
                    "db_path": {"type": "string"},
                    "table": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
            handler=select_sample,
        ),
        ToolSpec(
            name="explain_query",
            description="Explain a read-only SELECT query.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["db_path", "query"],
                "properties": {
                    "db_path": {"type": "string"},
                    "query": {"type": "string"},
                },
            },
            handler=explain_query,
        ),
        ToolSpec(
            name="validate_mapping",
            description="Validate required field mapping.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["required_fields", "mapping"],
                "properties": {
                    "required_fields": {"type": "array"},
                    "mapping": {"type": "object"},
                },
            },
            handler=validate_mapping,
        ),
    ]


def main() -> None:
    StdioCapabilityServer(name="db_read", tools=tool_specs()).run()


if __name__ == "__main__":
    main()
