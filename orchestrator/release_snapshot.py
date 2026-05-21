from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator.audit import utc_now


@dataclass(frozen=True)
class ReleaseSnapshotPreparer:
    output_root: Path = Path("runs/release-snapshots")

    def prepare(self, version: str) -> dict[str, Any]:
        snapshot_id = f"release-snapshot-{version}"
        out = self.output_root / version
        out.mkdir(parents=True, exist_ok=True)
        git_status = collect_git_status()
        snapshot = {
            "snapshot_id": snapshot_id,
            "version": version,
            "generated_at": utc_now(),
            "git_branch": git_status.get("branch", "unknown"),
            "commit_candidate": f"chore(control-layer): snapshot {version}",
            "tag_candidate": version,
            "included_changes": [
                "control-layer governance modules",
                "architecture backlog and artifact review evidence",
                "daily research runbook and tool request controls",
                "evolution ledger and release snapshot policy",
            ],
            "excluded_changes": [
                "D:/code/bytedance_comp business code",
                "D:/code/road_to_boss business code",
                ".env, token, credential, private files",
                "automatic GitHub push or release creation",
            ],
            "test_results": ["Run python -m unittest discover -s tests before release approval."],
            "blocking_risks": [
                "User approval is required before git add, commit, tag, push, or release.",
                "Secret scan status must be reviewed before upload.",
            ],
            "user_approval_status": "pending",
            "auto_git_add": False,
            "auto_commit": False,
            "auto_push": False,
            "auto_create_release": False,
            "git_status": git_status,
        }
        (out / "release_snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "release_snapshot.md").write_text(render_snapshot_markdown(snapshot), encoding="utf-8")
        (out / "git_status_summary.md").write_text(render_git_status(git_status), encoding="utf-8")
        (out / "commit_message.txt").write_text(snapshot["commit_candidate"] + "\n", encoding="utf-8")
        (out / "tag_message.txt").write_text(f"{version}: control-layer snapshot\n", encoding="utf-8")
        return snapshot

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        if self.output_root.exists():
            for path in self.output_root.iterdir():
                if not path.is_dir():
                    continue
                for name in [
                    "release_snapshot.json",
                    "release_snapshot.md",
                    "git_status_summary.md",
                    "commit_message.txt",
                    "tag_message.txt",
                ]:
                    if not (path / name).exists():
                        errors.append(f"{path.name}: missing {name}")
        return {
            "ok": not errors,
            "snapshot_root": str(self.output_root),
            "errors": errors,
        }


def collect_git_status() -> dict[str, Any]:
    try:
        branch_result = subprocess.run(
            ["git", "branch", "--show-current"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        status_result = subprocess.run(
            ["git", "status", "--short"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError, OSError) as exc:
        return {
            "available": False,
            "branch": "unknown",
            "status_short": "",
            "failure_reason": str(exc),
        }
    return {
        "available": branch_result.returncode == 0 and status_result.returncode == 0,
        "branch": branch_result.stdout.strip() or "unknown",
        "status_short": status_result.stdout.strip(),
        "failure_reason": ""
        if branch_result.returncode == 0 and status_result.returncode == 0
        else (branch_result.stderr + status_result.stderr).strip(),
    }


def render_snapshot_markdown(snapshot: dict[str, Any]) -> str:
    lines = [
        f"# Release Snapshot: {snapshot['version']}",
        "",
        f"- snapshot_id: `{snapshot['snapshot_id']}`",
        f"- generated_at: `{snapshot['generated_at']}`",
        f"- git_branch: `{snapshot['git_branch']}`",
        f"- user_approval_status: `{snapshot['user_approval_status']}`",
        "",
        "## Included Changes",
        "",
    ]
    lines.extend(f"- {item}" for item in snapshot["included_changes"])
    lines.extend(["", "## Excluded Changes", ""])
    lines.extend(f"- {item}" for item in snapshot["excluded_changes"])
    lines.extend(["", "## Blocking Risks", ""])
    lines.extend(f"- {item}" for item in snapshot["blocking_risks"])
    lines.extend(
        [
            "",
            "## Git Actions",
            "",
            "- auto_git_add: false",
            "- auto_commit: false",
            "- auto_push: false",
            "- auto_create_release: false",
            "",
            "This snapshot is a checklist only. Git actions require a separate approval task.",
        ]
    )
    return "\n".join(lines)


def render_git_status(git_status: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# Git Status Summary",
            "",
            f"- available: `{git_status.get('available')}`",
            f"- branch: `{git_status.get('branch')}`",
            f"- failure_reason: `{git_status.get('failure_reason')}`",
            "",
            "```text",
            str(git_status.get("status_short", "")),
            "```",
            "",
            "No git action was executed by this snapshot.",
        ]
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare release snapshot checklists without git mutation.")
    parser.add_argument("--output-root", default="runs/release-snapshots")
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--version", required=True)
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    preparer = ReleaseSnapshotPreparer(Path(args.output_root))
    if args.command == "prepare":
        print(json.dumps(preparer.prepare(args.version), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(preparer.validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
