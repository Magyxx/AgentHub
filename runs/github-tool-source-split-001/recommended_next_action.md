# Recommended Next Action

## If You Want Public Project Search

Use `github_public_search`.

Before another `approve_once`, configure or refresh the credential path for public GitHub search, then run metadata auth health check. If it remains expired, do not retry and do not switch tools automatically.

## If You Want Authorized Repo Read

Use `github_repo_read`.

Do not infer its health from the failed `github_public_search` path. It currently has `auth_status=unknown`, not unhealthy.

## What Not To Do

- Do not use deprecated `github_search`.
- Do not auto-switch to `web_search`.
- Do not clone repositories.
- Do not install dependencies.
- Do not generate executable task_plan from tool output.
