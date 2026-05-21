from __future__ import annotations

import json
from pathlib import Path

from orchestrator.graph import LocalProjectGraph, initial_state


def main() -> None:
    repo_path = Path.cwd()
    state = initial_state(
        user_requirement="建立 Codex + LangGraph + Executor Pool + MCP 的本地 V1 架构",
        repo_path=str(repo_path),
    )
    final_state = LocalProjectGraph().run(state)
    summary = {
        "request_id": final_state["request_id"],
        "completed": list(final_state["completed_tasks"]),
        "failed": list(final_state["failed_tasks"]),
        "test_result": final_state["test_result"],
        "merge_result": final_state["merge_result"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
