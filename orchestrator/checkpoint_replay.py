from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


class CheckpointReplay:
    def __init__(self, *, runs_root: str | Path = "runs") -> None:
        self.runs_root = Path(runs_root)

    def list_runs(self) -> list[dict[str, Any]]:
        if not self.runs_root.exists():
            return []
        rows = []
        for path in sorted(item for item in self.runs_root.iterdir() if item.is_dir()):
            rows.append(
                {
                    "run_id": path.name,
                    "path": str(path),
                    "audit_exists": (path / "audit.jsonl").exists(),
                    "has_task_plan": any(path.glob("task_plan*.json")),
                    "has_changed_files_snapshot": (path / "changed_files_snapshot.json").exists(),
                }
            )
        return rows

    def inspect(self, run_id: str) -> dict[str, Any]:
        run_dir = self.runs_root / run_id
        if not run_dir.exists():
            return {
                "ok": False,
                "run_id": run_id,
                "exists": False,
                "missing": ["run_dir"],
                "note": "missing is reported, not fabricated",
            }
        task_inputs = sorted(str(path.relative_to(run_dir)) for path in run_dir.rglob("task_input.json"))
        executor_results = sorted(str(path.relative_to(run_dir)) for path in run_dir.rglob("executor_result.json"))
        changed_snapshots = sorted(str(path.relative_to(run_dir)) for path in run_dir.rglob("changed_files_snapshot.json"))
        audit_exists = (run_dir / "audit.jsonl").exists()
        approval_trace = (run_dir / "approvals.db").exists() or _audit_mentions_approval(run_dir / "audit.jsonl")
        missing = []
        if not task_inputs:
            missing.append("task_input")
        if not executor_results:
            missing.append("executor_result")
        if not changed_snapshots:
            missing.append("changed_files_snapshot")
        if not audit_exists:
            missing.append("audit.jsonl")
        if not approval_trace:
            missing.append("approval_trace")
        return {
            "ok": True,
            "run_id": run_id,
            "exists": True,
            "task_inputs": task_inputs,
            "executor_results": executor_results,
            "changed_files_snapshots": changed_snapshots,
            "audit_exists": audit_exists,
            "approval_trace": approval_trace,
            "missing": missing,
            "note": "missing evidence is explicitly reported and not fabricated",
        }

    def validate(self) -> dict[str, Any]:
        runs = self.list_runs()
        inspected = [
            self.inspect(run_id)
            for run_id in (
                "bytedance-comp-scope-doc-001",
                "jiyuju-docs-constraints-001",
                "control-layer-effectiveness-001",
            )
            if (self.runs_root / run_id).exists()
        ]
        return {
            "ok": bool(runs),
            "run_count": len(runs),
            "inspected_count": len(inspected),
            "inspected": inspected,
        }


def render_replay_report(payload: dict[str, Any]) -> str:
    lines = ["# Checkpoint / Audit Replay Report", ""]
    lines.append(f"- ok: {payload.get('ok')}")
    lines.append(f"- run_count: {payload.get('run_count')}")
    lines.append(f"- inspected_count: {payload.get('inspected_count')}")
    lines.append("")
    for item in payload.get("inspected", []):
        lines.extend(
            [
                f"## {item['run_id']}",
                "",
                f"- task_input exists: {bool(item['task_inputs'])}",
                f"- executor_result exists: {bool(item['executor_results'])}",
                f"- changed_files_snapshot exists: {bool(item['changed_files_snapshots'])}",
                f"- audit.jsonl exists: {item['audit_exists']}",
                f"- approval trace exists: {item['approval_trace']}",
                f"- missing: {item['missing']}",
                "",
            ]
        )
    return "\n".join(lines)


def _audit_mentions_approval(path: Path) -> bool:
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    return "approval" in text or "approve" in text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Replay checkpoint and audit evidence without fabrication.")
    parser.add_argument("--runs-root", default="runs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    validate = sub.add_parser("validate")
    validate.add_argument("--output-json", default="")
    validate.add_argument("--output-md", default="")
    inspect_cmd = sub.add_parser("inspect")
    inspect_cmd.add_argument("--run-id", required=True)
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    replay = CheckpointReplay(runs_root=args.runs_root)
    if args.command == "list":
        print(json.dumps(replay.list_runs(), ensure_ascii=False, indent=2))
        return
    if args.command == "inspect":
        print(json.dumps(replay.inspect(args.run_id), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        result = replay.validate()
        if args.output_json:
            Path(args.output_json).parent.mkdir(parents=True, exist_ok=True)
            Path(args.output_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.output_md:
            Path(args.output_md).parent.mkdir(parents=True, exist_ok=True)
            Path(args.output_md).write_text(render_replay_report(result), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
