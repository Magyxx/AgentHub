# GitHub Tool Source Matrix

| Tool source | Purpose | Credential source | Risk | Public search | Repo read | Daily research use |
|---|---|---|---|---|---|---|
| `github_repo_read` | Read authorized repository files, README, docs, and code | ChatGPT/Codex GitHub Connector or repo connector | medium | no / unknown | yes | only when researching authorized repos |
| `github_public_search` | Search public GitHub projects | GitHub public API token, unauthenticated public API, or web search adapter | medium | yes | no / unknown | yes, with approval and cache |
| `github_pr_review` | Read or post PR review context | Codex GitHub PR review integration | high if posting review | no | PR-scoped | no for daily research |
| `github_action_codex` | Run Codex inside CI/CD | GitHub Actions secret / API key | high | no | repo-scoped | no for local self-upgrade |

## Current `github_search` Problem

The current `github_search` source conflates these cases. It declares only `external_tool`, `requires_network`, `requires_permission`, and `permission_action=ask`.

Missing fields:

- `tool_capability`: repo_read / public_search / pr_review / ci_action
- `credential_source`: chatgpt_connector / codex_connector / github_api_token / unauthenticated_public_api / external_wrapper
- `supports_public_search`
- `supports_repo_read`
- `auth_health_source`
- `requires_repo_selection`

## Recommended Split

- Replace or alias current `github_search` with `github_public_search`.
- Add `github_repo_read` for connected repository access.
- Keep `github_pr_review` separate from daily research.
- Keep `github_action_codex` out of local self-upgrade.
