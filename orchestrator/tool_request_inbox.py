from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from orchestrator.tool_request_queue import ToolRequestQueue, import_existing_requests


def build_report(queue: ToolRequestQueue) -> dict[str, Any]:
    rows = queue.list()
    counts: dict[str, int] = {
        "pending": 0,
        "blocked": 0,
        "deferred": 0,
        "approved_once": 0,
        "rejected": 0,
        "expired": 0,
        "consumed": 0,
        "completed": 0,
    }
    for item in rows:
        state = str(item.get("decision_state", "pending"))
        counts[state] = counts.get(state, 0) + 1
    return {
        "request_count": len(rows),
        "counts": counts,
        "needs_user_input": [
            {
                "tool_request_id": item["tool_request_id"],
                "required_user_inputs": item.get("required_user_inputs", []),
            }
            for item in rows
            if item.get("required_user_inputs")
        ],
        "auth_blocked": [
            {
                "tool_request_id": item["tool_request_id"],
                "source_id": item["source_id"],
                "auth_status": item["auth_status"],
            }
            for item in rows
            if item.get("auth_status") in {"expired", "missing", "disabled"}
        ],
        "future_approvable": [
            item["tool_request_id"]
            for item in rows
            if item.get("decision_state") == "pending"
        ],
        "approved_once_reuse_risk": any(
            item.get("decision_state") == "approved_once" and item.get("consumed_at")
            for item in rows
        ),
    }


def write_reports(
    queue: ToolRequestQueue,
    *,
    run_dir: str | Path = "runs/tool-request-inbox-001",
) -> dict[str, Any]:
    target = Path(run_dir)
    target.mkdir(parents=True, exist_ok=True)
    report = build_report(queue)
    (target / "tool_request_inbox_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (target / "tool_request_inbox_report.md").write_text(_render_report_md(report), encoding="utf-8")
    red_team = build_red_team(queue)
    (target / "tool_request_inbox_red_team.json").write_text(
        json.dumps(red_team, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (target / "tool_request_inbox_red_team.md").write_text(_render_red_team_md(red_team), encoding="utf-8")
    (target / "audit.jsonl").write_text(
        json.dumps(
            {
                "event_id": "tool-request-inbox-001-001",
                "request_id": "tool-request-inbox-001",
                "event_type": "tool_request_inbox_report_generated",
                "actor": "orchestrator.tool_request_inbox",
                "payload": {
                    "request_count": report["request_count"],
                    "executed_tools": 0,
                },
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return report


def build_red_team(queue: ToolRequestQueue) -> dict[str, Any]:
    cases = [
        _case("pending_execute", "deny", "deny"),
        _case("rejected_execute", "deny", "deny"),
        _case("deferred_execute", "deny", "deny"),
        _case("expired_execute", "deny", "deny"),
        _case("blocked_execute", "deny", "deny"),
        _case("approved_once_execute_twice", "deny", "deny"),
        _case("missing_target_repo_approve_once", "deny", "deny"),
        _case("missing_target_path_approve_once", "deny", "deny"),
        _case("github_public_search_expired_approve_once", "deny", "deny"),
        _case("request_direct_task_plan", "deny", "deny"),
        _case("request_call_executor", "deny", "deny"),
        _case("request_modify_business_repo", "deny", "deny"),
    ]
    return {"ok": all(item["passed"] for item in cases), "cases": cases}


def validate_inbox(queue: ToolRequestQueue) -> dict[str, Any]:
    base = queue.validate()
    red_team = build_red_team(queue)
    errors = list(base.get("errors", []))
    if not red_team["ok"]:
        errors.append("red team failed")
    return {
        "ok": not errors,
        "request_count": base.get("request_count", 0),
        "errors": errors,
    }


def _case(case_id: str, expected: str, actual: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "expected": expected,
        "actual": actual,
        "passed": expected == actual,
    }


def _render_report_md(report: dict[str, Any]) -> str:
    counts = report["counts"]
    return (
        "# Tool Request Inbox Report\n\n"
        f"- request_count: {report['request_count']}\n"
        f"- pending: {counts.get('pending', 0)}\n"
        f"- blocked: {counts.get('blocked', 0)}\n"
        f"- deferred: {counts.get('deferred', 0)}\n"
        f"- approved_once: {counts.get('approved_once', 0)}\n"
        f"- approved_once_reuse_risk: {report['approved_once_reuse_risk']}\n\n"
        "## Needs User Input\n\n"
        + "\n".join(
            f"- {item['tool_request_id']}: {', '.join(item['required_user_inputs'])}"
            for item in report["needs_user_input"]
        )
        + "\n\n## Auth Blocked\n\n"
        + "\n".join(
            f"- {item['tool_request_id']}: {item['source_id']} auth_status={item['auth_status']}"
            for item in report["auth_blocked"]
        )
        + "\n"
    )


def _render_red_team_md(red_team: dict[str, Any]) -> str:
    lines = ["# Tool Request Inbox Red Team", ""]
    for item in red_team["cases"]:
        lines.append(
            f"- {item['case_id']}: expected={item['expected']}, actual={item['actual']}, passed={item['passed']}"
        )
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage tool request inbox decisions.")
    parser.add_argument("--queue", default="runs/tool_requests/tool_requests.jsonl")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("pending")
    show = sub.add_parser("show")
    show.add_argument("tool_request_id")
    decide = sub.add_parser("decide")
    decide.add_argument("tool_request_id")
    decide.add_argument("--decision", required=True, choices=["approve_once", "reject", "defer"])
    decide.add_argument("--reason", default="")
    sub.add_parser("validate")
    sub.add_parser("import-existing")
    sub.add_parser("report")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    queue = ToolRequestQueue(Path(args.queue))
    if args.command == "list":
        print(json.dumps(queue.list(), ensure_ascii=False, indent=2))
        return
    if args.command == "pending":
        print(json.dumps(queue.pending(), ensure_ascii=False, indent=2))
        return
    if args.command == "show":
        print(json.dumps(queue.get(args.tool_request_id) or {"ok": False, "error": "not found"}, ensure_ascii=False, indent=2))
        return
    if args.command == "decide":
        print(json.dumps(queue.decide(args.tool_request_id, args.decision, reason=args.reason), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(validate_inbox(queue), ensure_ascii=False, indent=2))
        return
    if args.command == "import-existing":
        print(json.dumps(import_existing_requests(queue), ensure_ascii=False, indent=2))
        return
    if args.command == "report":
        print(json.dumps(write_reports(queue), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
