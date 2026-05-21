from __future__ import annotations

import os
import subprocess
from pathlib import Path

from mcp_servers.common import StdioCapabilityServer, ToolSpec


def get_env_summary(repo_path: str = ".") -> dict:
    root = Path(repo_path).resolve()
    return {
        "repo_path": str(root),
        "python": os.sys.version.split()[0],
        "has_env_file": (root / ".env").exists(),
        "secrets": "redacted",
    }


def healthcheck(repo_path: str = ".") -> dict:
    root = Path(repo_path).resolve()
    return {"ok": root.exists(), "repo_path": str(root)}


def run_tests(command: str = "python -m unittest discover -s tests", repo_path: str = ".") -> dict:
    allowed_prefixes = (
        "python -m unittest",
        "python -c",
        "pytest",
        "ruff",
        "mypy",
    )
    if not command.startswith(allowed_prefixes):
        return {
            "passed": False,
            "exit_code": 126,
            "stdout": "",
            "stderr": "command is not allowlisted",
        }
    completed = subprocess.run(
        command,
        cwd=repo_path,
        shell=True,
        capture_output=True,
        text=True,
        timeout=600,
    )
    return {
        "passed": completed.returncode == 0,
        "exit_code": completed.returncode,
        "stdout": completed.stdout[-4000:],
        "stderr": completed.stderr[-4000:],
    }


def tail_logs(path: str, max_chars: int = 4000) -> dict:
    log_path = Path(path)
    if not log_path.exists():
        return {"ok": False, "error": "log file not found"}
    return {"ok": True, "content": log_path.read_text(encoding="utf-8")[-max_chars:]}


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="get_env_summary",
            description="Return a sanitized local environment summary.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {"repo_path": {"type": "string"}},
            },
            handler=get_env_summary,
        ),
        ToolSpec(
            name="healthcheck",
            description="Check whether the repo path exists.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {"repo_path": {"type": "string"}},
            },
            handler=healthcheck,
        ),
        ToolSpec(
            name="run_tests",
            description="Run an allowlisted local test command.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "command": {"type": "string"},
                    "repo_path": {"type": "string"},
                },
            },
            handler=run_tests,
        ),
        ToolSpec(
            name="tail_logs",
            description="Read the tail of a local log file.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["path"],
                "properties": {
                    "path": {"type": "string"},
                    "max_chars": {"type": "integer"},
                },
            },
            handler=tail_logs,
        ),
    ]


def main() -> None:
    StdioCapabilityServer(name="project_env", tools=tool_specs()).run()


if __name__ == "__main__":
    main()
