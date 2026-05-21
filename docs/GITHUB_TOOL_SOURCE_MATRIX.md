# GitHub Tool Source Matrix

## Why Split GitHub Sources

`github_search` is deprecated because it was ambiguous between two different capabilities:

- reading repositories the user has authorized through a connector
- searching public GitHub projects

Those two paths may use different credentials, permissions, scopes, cache behavior, and failure modes.

## Sources

| Source | Purpose | Auth Source | Repo Read | Public Search | Risk | Default Mode |
|---|---|---|---:|---:|---|---|
| `github_repo_read` | 读取用户已授权仓库中的代码、README、文档或文件结构 | `chatgpt_or_codex_github_connector` | yes | no | medium | `real_tool_request` |
| `github_public_search` | 搜索公开 GitHub 项目和仓库 | `github_api_token_or_external_search` | no | yes | medium | `real_tool_request` |
| `github_pr_review` | 对 GitHub PR 做 Codex review 或评论 | `codex_github_pr_integration` | yes | no | high | `disabled` |
| `github_action_codex` | 在 GitHub Actions 中运行 Codex 自动化 | `github_actions_secret` | yes | no | high | `disabled` |
| `github_search` | Deprecated ambiguous source | `ambiguous` | no | no | medium | `disabled` |

## Rules

- `github_public_search` failure must not contaminate `github_repo_read`.
- `github_repo_read` unknown auth status is not the same as unhealthy.
- `github_pr_review` and `github_action_codex` remain disabled for daily research.
- `github_search` must not be used for new real tool requests.
- Healthy auth still does not mean execution is allowed; each real call still needs `approve_once`.
