# Worker Claim Report

```json
{
  "first_claim": {
    "ok": true,
    "claim": {
      "claim_id": "claim-c35a4b4b-cab6-45e4-a1f3-f19ff0bde1e7",
      "task_envelope_id": "env-45cc7da5-459a-41ff-a694-a7109389dcbb",
      "worker": "mock-worker-1",
      "status": "completed",
      "created_at": "2026-05-20T13:36:05.049387+00:00",
      "expires_at": "2026-05-20T13:41:05.049387+00:00"
    },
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
  "duplicate_claim": {
    "ok": false,
    "reason": "task is not claimable: claimed"
  },
  "expired_reclaim": {
    "ok": true,
    "expired": [
      {
        "claim_id": "claim-52bc4687-5981-45e4-95f1-6711637bddd1",
        "task_envelope_id": "env-b14c8316-facb-43e9-9431-a2082a8ff870",
        "worker": "mock-worker-expire-1",
        "status": "expired",
        "created_at": "2026-05-20T13:36:05.061993+00:00",
        "expires_at": "2026-05-20T13:36:04.062995+00:00"
      }
    ],
    "reclaimed": {
      "ok": true,
      "claim": {
        "claim_id": "claim-30abca85-a808-4722-be4f-52aee824ca8f",
        "task_envelope_id": "env-b14c8316-facb-43e9-9431-a2082a8ff870",
        "worker": "mock-worker-expire-2",
        "status": "claimed",
        "created_at": "2026-05-20T13:36:05.063996+00:00",
        "expires_at": "2026-05-20T13:41:05.063996+00:00"
      },
      "envelope": {
        "task_envelope_id": "env-b14c8316-facb-43e9-9431-a2082a8ff870",
        "source_type": "user_request",
        "source_id": "claim-expiry-drill",
        "project_id": "control_layer",
        "request_id": "task-acquisition-hardening-001",
        "task_id": "mock-claim-expiry-001",
        "mode": "dry_run",
        "approval_state": "not_required",
        "permission_state": "passed",
        "queue_state": "claimed",
        "executor_type": "mock",
        "allowed_files": [
          "runs/task-acquisition-hardening-001/claim-expiry.md"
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
        "created_at": "2026-05-20T13:36:05.060991+00:00",
        "claimed_by": "mock-worker-expire-2",
        "claim_id": "claim-30abca85-a808-4722-be4f-52aee824ca8f",
        "claim_expires_at": "2026-05-20T13:41:05.063996+00:00"
      }
    }
  }
}
```
