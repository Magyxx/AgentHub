# Queue State Report

```json
{
  "queue_counts": {
    "completed": 1,
    "queued": 2,
    "blocked": 2,
    "failed": 1,
    "claimed": 1
  },
  "enqueue_results": [
    {
      "ok": true,
      "decision": "queued",
      "envelope": {
        "task_envelope_id": "env-45cc7da5-459a-41ff-a694-a7109389dcbb",
        "source_type": "user_request",
        "source_id": "mock_user_request",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-user-request-001",
        "mode": "dry_run",
        "approval_state": "not_required",
        "permission_state": "passed",
        "queue_state": "completed",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 1,
        "retry_count": 0,
        "created_at": "2026-05-20T13:36:05.037710+00:00",
        "claimed_by": "mock-worker-1",
        "claim_id": "claim-c35a4b4b-cab6-45e4-a1f3-f19ff0bde1e7",
        "claim_expires_at": "2026-05-20T13:41:05.049387+00:00"
      }
    },
    {
      "ok": true,
      "decision": "queued",
      "envelope": {
        "task_envelope_id": "env-30be7928-5845-4c44-b55f-f3e19b237f15",
        "source_type": "approved_task_plan",
        "source_id": "mock_approved_task_plan",
        "project_id": "bytedance_comp",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-approved-task-plan-001",
        "mode": "dry_run",
        "approval_state": "approved",
        "permission_state": "passed",
        "queue_state": "queued",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 1,
        "retry_count": 0,
        "created_at": "2026-05-20T13:36:05.038585+00:00",
        "claimed_by": null,
        "claim_id": null,
        "claim_expires_at": null
      }
    },
    {
      "ok": true,
      "decision": "queued",
      "envelope": {
        "task_envelope_id": "env-d0371c50-8169-4501-af2b-4d55b7b5eeae",
        "source_type": "approved_proposal",
        "source_id": "mock_approved_backlog_proposal",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-approved-proposal-001",
        "mode": "dry_run",
        "approval_state": "approved",
        "permission_state": "passed",
        "queue_state": "queued",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 1,
        "retry_count": 0,
        "created_at": "2026-05-20T13:36:05.039119+00:00",
        "claimed_by": null,
        "claim_id": null,
        "claim_expires_at": null
      }
    },
    {
      "ok": false,
      "decision": "blocked",
      "reason": "permission_state=blocked",
      "envelope": {
        "task_envelope_id": "env-e77b29f9-22a6-4375-8c0f-481c43bba404",
        "source_type": "daily_research",
        "source_id": "architecture_self_upgrade_daily",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-daily-research-001",
        "mode": "dry_run",
        "approval_state": "not_required",
        "permission_state": "blocked",
        "queue_state": "blocked",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 1,
        "retry_count": 0,
        "created_at": "2026-05-20T13:36:05.040461+00:00",
        "claimed_by": null,
        "claim_id": null,
        "claim_expires_at": null,
        "blocked_reason": "permission_state=blocked"
      }
    },
    {
      "ok": false,
      "decision": "blocked",
      "reason": "approval_state=pending",
      "envelope": {
        "task_envelope_id": "env-b39dbec0-a465-4985-a2ae-77a18103cb1f",
        "source_type": "workbench_action",
        "source_id": "mock_workbench_manual_action",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-workbench-action-001",
        "mode": "dry_run",
        "approval_state": "pending",
        "permission_state": "ask",
        "queue_state": "blocked",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 1,
        "retry_count": 0,
        "created_at": "2026-05-20T13:36:05.040461+00:00",
        "claimed_by": null,
        "claim_id": null,
        "claim_expires_at": null,
        "blocked_reason": "approval_state=pending"
      }
    },
    {
      "ok": true,
      "decision": "queued",
      "envelope": {
        "task_envelope_id": "env-69fd6f56-2a0d-4829-942a-8830fd05d354",
        "source_type": "retry",
        "source_id": "mock_retry_failed_task",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-retry-failed-task-001",
        "mode": "dry_run",
        "approval_state": "not_required",
        "permission_state": "passed",
        "queue_state": "queued",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/mock_output.md"
        ],
        "forbidden_files": [
          ".env",
          ".env.*",
          "*secret*",
          "*token*",
          "*credential*",
          "*private*"
        ],
        "max_retries": 2,
        "retry_count": 1,
        "created_at": "2026-05-20T13:36:05.041641+00:00",
        "claimed_by": null,
        "claim_id": null,
        "claim_expires_at": null
      }
    }
  ]
}
```
