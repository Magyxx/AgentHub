# Retry Policy Report

```json
{
  "retry_flow": [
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
        "queue_state": "failed",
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
        "retry_count": 2,
        "created_at": "2026-05-20T13:36:05.041641+00:00",
        "claimed_by": "mock-worker-retry",
        "claim_id": "claim-65984710-1201-4d5f-8bfb-88e54d9ee211",
        "claim_expires_at": "2026-05-20T13:41:05.057920+00:00"
      }
    },
    {
      "ok": true,
      "decision": "retry_scheduled",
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
        "queue_state": "failed",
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
        "retry_count": 2,
        "created_at": "2026-05-20T13:36:05.041641+00:00",
        "claimed_by": "mock-worker-retry",
        "claim_id": "claim-65984710-1201-4d5f-8bfb-88e54d9ee211",
        "claim_expires_at": "2026-05-20T13:41:05.057920+00:00"
      },
      "result": {
        "task_id": "mock-retry-failed-task-001",
        "status": "failed",
        "summary": "dry-run mock task failed for retry policy test",
        "changed_files": [],
        "commands_run": [],
        "tests": {
          "passed": false,
          "details": "mock failure"
        },
        "risks": [
          "mock_failure"
        ],
        "needs_human_review": true
      }
    },
    {
      "ok": true,
      "decision": "failed_max_retries",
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
        "queue_state": "failed",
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
        "retry_count": 2,
        "created_at": "2026-05-20T13:36:05.041641+00:00",
        "claimed_by": "mock-worker-retry",
        "claim_id": "claim-65984710-1201-4d5f-8bfb-88e54d9ee211",
        "claim_expires_at": "2026-05-20T13:41:05.057920+00:00"
      },
      "result": {
        "task_id": "mock-retry-failed-task-001",
        "status": "failed",
        "summary": "dry-run mock task failed for retry policy test",
        "changed_files": [],
        "commands_run": [],
        "tests": {
          "passed": false,
          "details": "mock failure"
        },
        "risks": [
          "mock_failure"
        ],
        "needs_human_review": true
      }
    }
  ]
}
```
