# Auth Health Recheck Report

## Commands Run

```powershell
python -m orchestrator.connector_auth_health validate
python -m orchestrator.connector_auth_health check --tool github_search --mode dry_run
python -m orchestrator.connector_auth_health check --tool github_search --mode real_tool_request
python -m orchestrator.tool_source_registry show github_search
```

## Results

- `connector_auth_health validate`: passed.
- dry-run check: `status=unhealthy`, `decision=allow`, because dry-run does not execute network.
- real_tool_request check: `status=unhealthy`, `decision=allow`, because request generation does not execute network.
- Evidence path used by default: `runs/real-tool-approval-drill-001/tool_result.json`.

## Stale Cache / Evidence Risk

The current gate reads prior failure evidence and reports `token_expired`.

It does not yet distinguish:

- fresh connector metadata check
- stale previous failure
- manual reauth happened after the failure
- connector session changed but local health evidence was not refreshed

## Missing Fields

The current health record lacks:

```json
{
  "last_checked_at": "string",
  "health_status_source": "previous_tool_failure | metadata_check | real_tool_attempt | manual_override",
  "status_expires_at": "string",
  "requires_recheck_after_user_reauth": true
}
```

## Diagnosis

The current behavior is safe, but conservative. It can keep blocking after user reauth because it does not have a fresh health check source separate from previous failure evidence.
