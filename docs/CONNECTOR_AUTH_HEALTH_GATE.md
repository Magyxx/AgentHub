# Connector Auth Health Gate

## Purpose

Connector Auth Health Gate blocks real tool execution when the connector's last known auth state is unhealthy or unknown.

It exists because the first `approve_once github_search` drill failed with `401 token_expired`. The correct response is not to retry, switch tools, or fake results. The correct response is to record the failure and require the user to refresh the connector before another approved attempt.

## Rules

- `real_tool_request` may be generated without healthy auth because it does not execute network calls.
- `real_tool` must pass connector auth health before execution.
- `token_expired`, `bad_credentials`, `invalid_token`, `unauthorized`, `forbidden`, `401`, and `403` block execution.
- The gate must not read `.env`, secrets, tokens, credentials, or private files.
- The gate must not clone repositories, install dependencies, or run remote scripts.
- A failed health gate cannot generate task_plan, call executor, or create proposal.

## User Action

For GitHub connector failures, the user must refresh or reconnect the GitHub connector and then issue a new explicit `approve_once`.

The previous `approve_once` is consumed by the failed attempt and cannot be reused.

## CLI

```powershell
python -m orchestrator.connector_auth_health check --tool github_search
python -m orchestrator.connector_auth_health run --tool github_search
python -m orchestrator.connector_auth_health validate
```
