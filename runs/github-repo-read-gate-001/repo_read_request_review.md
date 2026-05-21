# GitHub Repo Read Request Review

## Request

- request_id: github-repo-read-request-001
- source_id: github_repo_read
- mode: real_tool_request
- risk_level: medium
- purpose: 验证已授权仓库读取路径，不搜索公开 GitHub

## Required User Input

- target_repo: NEEDS_USER_INPUT
- target_path: NEEDS_USER_INPUT

Default suggested paths, pending user confirmation:

- README.md
- docs/
- architecture/

## Boundary

This request does not execute repository reads. It does not use deprecated `github_search` and does not use `github_public_search`.

Forbidden actions:

- modify_code
- clone_repo
- install_dependencies
- run_remote_code
- generate_task_plan
- call_executor
- read_secret
- write_business_repo

## Decision

Current decision: pending.

Available decisions:

- approve_once
- reject
- defer

`approve_once` must specify exact `target_repo` and exact `target_path`.
