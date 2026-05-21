# GitHub Repo Read Auth Health Report

## github_repo_read

- auth_status: unknown
- decision for dry_run: allow
- can_generate_real_tool_request: true
- can_execute_real_tool: false
- auth_source: chatgpt_or_codex_github_connector
- supports_repo_read: true
- supports_public_search: false

`github_repo_read` is not marked unhealthy. Its status is unknown because no fresh repo-read health check against a specific authorized repo/path has been approved.

## github_public_search

- auth_status: expired
- decision for dry_run: allow
- can_generate_real_tool_request: true
- can_execute_real_tool: false
- auth_source: github_api_token_or_external_search
- supports_repo_read: false
- supports_public_search: true

`github_public_search` remains expired from the old `401 token_expired` evidence.

## Isolation

Passed. `github_public_search` expired status does not pollute `github_repo_read`.

## Next Required User Input

- target_repo
- target_path
- decision: approve_once / reject / defer

Without these, no repository read is allowed.
