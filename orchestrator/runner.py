from __future__ import annotations

import argparse
import json
from pathlib import Path

from orchestrator.approval_store import SQLiteApprovalStore
from orchestrator.audit import AuditLogger
from orchestrator.checkpoints import CheckpointStore
from orchestrator.graph import LocalProjectGraph, initial_state
from orchestrator.planner import TaskPlan, create_default_plan, load_task_plan, write_task_plan
from orchestrator.project_profiles import (
    build_plan_from_profile,
    load_project_profile,
    load_task_template,
    parse_vars,
)
from orchestrator.state_store import SQLiteStateStore


def main() -> None:
    args = _parse_args()
    repo_path = Path(args.repo).resolve()

    if args.plan:
        plan = load_task_plan(args.plan, default_repo_path=repo_path)
    elif args.project_profile and args.template:
        profile = load_project_profile(args.project_profile)
        if args.repo != ".":
            profile["repo_path"] = str(repo_path)
        template = load_task_template(args.template)
        variables = parse_vars(args.var)
        variables["user_requirement"] = args.requirement
        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables=variables,
            user_requirement=args.requirement,
            request_id=args.request_id,
        )
        write_task_plan(plan, Path("runs") / plan["request_id"] / "task_plan.json")
    else:
        plan = create_default_plan(args.requirement, repo_path=repo_path)
        write_task_plan(plan, Path("runs") / plan["request_id"] / "task_plan.json")

    run_dir = Path(args.run_dir) if args.run_dir else Path("runs") / plan["request_id"]
    if args.write_plan_only:
        output_path = Path(args.output) if args.output else run_dir / "task_plan.json"
        write_task_plan(plan, output_path)
        print(json.dumps({"request_id": plan["request_id"], "task_plan": str(output_path)}, ensure_ascii=False, indent=2))
        return

    final_state = run_plan(plan, run_dir=run_dir, max_workers=args.max_workers)

    output_path = Path(args.output) if args.output else run_dir / "final_state.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(final_state, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "request_id": final_state["request_id"],
        "completed": list(final_state["completed_tasks"]),
        "failed": list(final_state["failed_tasks"]),
        "execution_batches": final_state["integration_plan"].get("execution_batches", []),
        "approvals": final_state["approvals"],
        "output": str(output_path),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def run_plan(plan: TaskPlan, *, run_dir: str | Path | None = None, max_workers: int = 4) -> dict:
    run_path = Path(run_dir) if run_dir else Path("runs") / plan["request_id"]
    run_path.mkdir(parents=True, exist_ok=True)
    state = initial_state(
        user_requirement=plan["user_requirement"],
        repo_path=plan["repo_path"],
        base_branch=plan["base_branch"],
    )
    state["request_id"] = plan["request_id"]
    state["tasks"] = plan["tasks"]
    graph = LocalProjectGraph(
        store=SQLiteStateStore(run_path / "orchestrator.db"),
        audit=AuditLogger(run_path / "audit.jsonl"),
        approval_store=SQLiteApprovalStore(run_path / "approvals.db"),
        checkpoint_store=CheckpointStore(run_path),
        max_workers=max_workers,
    )
    return graph.run(state)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a structured local multi-agent task plan.")
    parser.add_argument("--plan", help="Path to task_plan.json")
    parser.add_argument("--project-profile", help="Path to project_profile.json")
    parser.add_argument("--template", help="Path to task template JSON")
    parser.add_argument("--var", action="append", help="Template variable in key=value form")
    parser.add_argument("--request-id", help="Request id for generated plan")
    parser.add_argument("--repo", default=".", help="Repository path")
    parser.add_argument(
        "--requirement",
        default="Run default V1.0 smoke task plan",
        help="Requirement used when --plan is omitted",
    )
    parser.add_argument("--output", help="Optional final_state.json output path")
    parser.add_argument("--run-dir", help="Optional run directory")
    parser.add_argument("--max-workers", type=int, default=4, help="Max workers per execution batch")
    parser.add_argument("--write-plan-only", action="store_true", help="Generate task_plan.json without running it")
    return parser.parse_args()


if __name__ == "__main__":
    main()
