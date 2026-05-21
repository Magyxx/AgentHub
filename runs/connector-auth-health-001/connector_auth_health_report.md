# Connector Auth Health Report

- tool_name: github_search
- connector_id: github
- status: unhealthy
- decision: deny
- real_tool_allowed_now: False
- reason: last real_tool attempt failed due to connector authentication
- next_user_action: Refresh or reconnect the GitHub connector, then request a new approve_once.
- no_secret_read: True
- no_network_executed: True
- no_business_repo_modified: True

## Boundary

- This gate checks known connector auth health before real_tool execution.
- It does not read tokens, secrets, .env files, or private credentials.
- real_tool_request remains allowed because it does not execute network calls.
