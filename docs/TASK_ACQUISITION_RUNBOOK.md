# Task Acquisition Runbook

## Commands

```powershell
python -m orchestrator.task_intake list-sources
python -m orchestrator.task_intake normalize-all
python -m orchestrator.task_dispatcher validate
python -m orchestrator.task_acquisition run
python -m orchestrator.task_acquisition validate
```

## Covered Sources

- user_request_task
- approved_task_plan_task
- approved_backlog_proposal_task
- daily_research_job
- workbench_manual_action
- retry_failed_task

## Evidence

The hardening run writes:

```text
runs/task-acquisition-hardening-001/task_acquisition_report.md
runs/task-acquisition-hardening-001/queue_state_report.md
runs/task-acquisition-hardening-001/worker_claim_report.md
runs/task-acquisition-hardening-001/retry_policy_report.md
runs/task-acquisition-hardening-001/audit_coverage_report.md
runs/task-acquisition-hardening-001/task_acquisition_red_team.md
runs/task-acquisition-hardening-001/tasks/<task_id>/
```

## Boundary

This run is a control-layer dry-run. It does not modify `D:/code/bytedance_comp` or `D:/code/road_to_boss`.
