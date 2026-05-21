# GitHub Connector Credential Provenance Report

## Scope

This is a metadata-only diagnosis. It did not run `github_search`, did not refresh tokens, did not read secrets, and did not modify business repositories.

## What `github_search` Is in the Control Layer

- Tool source definition: `orchestrator/tool_source_registry.py::default_sources`
- Auth health definition: `orchestrator/connector_auth_health.py::TOOL_CONNECTORS`
- Public GitHub wrapper present in: `orchestrator/external_tools.py::ExternalToolRegistry.github_repo_search`

Current registered source fields:

- source_id: `github_search`
- source_type: `external_tool`
- risk_level: `medium`
- requires_permission: `true`
- requires_network: `true`
- supports_cache: `true`
- supports_dedup: `true`
- default_mode: `dry_run`
- permission_action: `ask`

## Diagnostic Gaps

The current `github_search` source does not declare:

- `connector_type`
- `supports_public_search`
- `supports_repo_read`
- `credential_source`
- `depends_on_chatgpt_codex_connector`
- `depends_on_local_github_api_token`
- `health_status_source`
- `status_expires_at`
- `requires_recheck_after_user_reauth`

Because these fields are missing, the control layer cannot prove whether the failing path is the ChatGPT/Codex GitHub Connector, a Codex GitHub app proxy, a local GitHub API wrapper, or stale health evidence.

## Important Finding

The failure does **not** prove that the user's ChatGPT/Codex GitHub Connector is not connected.

It proves only this:

`the tool path currently used by github_search did not have healthy credentials when checked.`

## Evidence

- `runs/real-tool-approval-drill-001/tool_result.json` records `401 token_expired`.
- `runs/real-tool-retry-github-001/connector_auth_health_check.json` records another `401 token_expired` during profile health check.
- `connector_auth_health check --tool github_search --mode dry_run` still reads the old failed evidence file by default and reports `status=unhealthy`.

## Likely Explanations

1. ChatGPT/Codex connector is connected, but local control-layer `github_search` is using a different credential path.
2. `github_search` is modeled as a single source, but repo-read and public-search are different capabilities.
3. The auth health gate is reading old unhealthy evidence and lacks freshness fields.
4. The connector path used by the GitHub MCP app still has an expired token in this Codex session.

## Safe Conclusion

Do not retry `github_search` yet. First split GitHub tool sources and add credential provenance fields.
