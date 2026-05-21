from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from orchestrator.audit import utc_now


@dataclass(frozen=True)
class ToolObservabilityStore:
    path: Path = Path("runs/tool_observability/tool_calls.jsonl")

    def record(self, payload: dict[str, Any]) -> dict[str, Any]:
        item = {
            "tool_call_id": payload.get("tool_call_id") or f"tool-call-{uuid4()}",
            "tool_name": payload["tool_name"],
            "agent_id": payload.get("agent_id", "unknown"),
            "mode": payload.get("mode", "dry_run"),
            "started_at": payload.get("started_at") or utc_now(),
            "ended_at": payload.get("ended_at") or utc_now(),
            "duration_ms": int(payload.get("duration_ms", 0)),
            "status": payload.get("status", "blocked"),
            "risk_level": payload.get("risk_level", "low"),
            "permission_decision": payload.get("permission_decision", "ask"),
            "cache_hit": bool(payload.get("cache_hit", False)),
            "result_count": int(payload.get("result_count", 0)),
            "failure_reason": payload.get("failure_reason"),
            "estimated_cost": float(payload.get("estimated_cost", 0.0)),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
        return item

    def list(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def summary(self) -> dict[str, Any]:
        rows = self.list()
        count = len(rows)
        success = sum(1 for item in rows if item.get("status") == "success")
        failed = sum(1 for item in rows if item.get("status") == "failed")
        blocked = sum(1 for item in rows if item.get("status") == "blocked")
        asks = sum(1 for item in rows if item.get("permission_decision") == "ask")
        cache_hits = sum(1 for item in rows if item.get("cache_hit"))
        durations = [int(item.get("duration_ms", 0)) for item in rows]
        return {
            "tool_call_count": count,
            "success_rate": success / count if count else 0.0,
            "failure_rate": failed / count if count else 0.0,
            "blocked_count": blocked,
            "ask_count": asks,
            "cache_hit_rate": cache_hits / count if count else 0.0,
            "average_duration_ms": statistics.mean(durations) if durations else 0,
            "estimated_cost": sum(float(item.get("estimated_cost", 0.0)) for item in rows),
        }

    def failures(self) -> list[dict[str, Any]]:
        return [item for item in self.list() if item.get("status") in {"failed", "blocked"}]

    def validate(self) -> dict[str, Any]:
        errors = []
        for item in self.list():
            if item.get("status") == "failed" and not item.get("failure_reason"):
                errors.append(f"{item.get('tool_call_id')}: failed call needs failure_reason")
            if item.get("mode") == "real_tool" and item.get("permission_decision") not in {"allow", "ask"}:
                errors.append(f"{item.get('tool_call_id')}: real_tool needs permission decision")
        return {"ok": not errors, "tool_call_count": len(self.list()), "errors": errors}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Summarize tool call observability.")
    parser.add_argument("--path", default="runs/tool_observability/tool_calls.jsonl")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("summary")
    sub.add_parser("failures")
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    store = ToolObservabilityStore(Path(args.path))
    if args.command == "summary":
        print(json.dumps(store.summary(), ensure_ascii=False, indent=2))
        return
    if args.command == "failures":
        print(json.dumps(store.failures(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(store.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
