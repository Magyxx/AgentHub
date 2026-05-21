# GitHub Tool Source Matrix

## Answers

1. 读取授权仓库：`github_repo_read`
2. 搜索公开 GitHub：`github_public_search`
3. PR review：`github_pr_review`
4. GitHub Action：`github_action_codex`
5. 当前 disabled：`github_pr_review`、`github_action_codex`、`github_search`
6. 当前 unknown：`github_repo_read`
7. 当前 unhealthy/expired：`github_public_search`
8. 旧 `github_search` deprecated：它混淆 connected repo read 和 public GitHub search。
9. 如果要搜索公开项目：配置并审批 `github_public_search`
10. 如果只读取已授权仓库：使用 `github_repo_read`

## Current Health

| Source | Auth Status | Can Request | Can Execute |
|---|---|---:|---:|
| `github_repo_read` | unknown | yes | no |
| `github_public_search` | expired | yes | no |
| `github_pr_review` | disabled | no | no |
| `github_action_codex` | disabled | no | no |
| `github_search` | disabled / deprecated | no | no |

## Boundary

No real GitHub search was executed in this run. No token, secret, credential, or private file was read.
