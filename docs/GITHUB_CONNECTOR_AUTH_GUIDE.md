# GitHub Connector Auth Guide

## Key Distinction

ChatGPT / Codex Connector 连接成功不等于本地控制层 `github_public_search` 可用。

读取授权仓库和搜索公开 GitHub 是两种能力。它们可能使用不同认证来源，也可能处于不同健康状态。

## Source Types

### github_repo_read

用于读取用户已授权仓库中的代码、README、文档或文件结构。认证来源是 `chatgpt_or_codex_github_connector`。

### github_public_search

用于搜索公开 GitHub 项目。它可能需要单独的 GitHub API token、外部搜索服务或经审批的 web search。

### github_pr_review

用于 PR review 或评论。默认 disabled，因为它可能产生外部写入。

### github_action_codex

用于 GitHub Actions 中运行 Codex 自动化。默认 disabled，不用于本地 self-upgrade。

## Deprecated Source

旧 `github_search` 已弃用，因为它语义不清，混淆了 repo read 和 public search。

## Safety Rules

- 控制层不会自动读取 token。
- 控制层不会自动刷新 token。
- 控制层不会自动换工具绕过认证失败。
- 每次真实工具调用仍需 `approve_once`。
- 工具失败不能伪造结果。
- 工具结果不能直接进入 executable task_plan。
