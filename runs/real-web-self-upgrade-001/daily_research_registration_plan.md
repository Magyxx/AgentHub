# Daily Research 注册计划

## 1. 当前 daily job 名称

```text
architecture_self_upgrade_daily
```

## 2. 默认模式

```text
real_tool_request
```

含义：每日自动生成真实联网请求，等待用户逐次审批。默认不自动真实联网。

## 3. 默认工具

```text
web_search
```

不使用：

```text
deprecated github_search
github_public_search
github_repo_read
```

原因：

1. `github_search` 已 deprecated。
2. `github_public_search` 当前 auth expired。
3. `github_repo_read` 只用于读取已授权仓库，不用于公开搜索。

## 4. 默认查询主题

```text
AI coding agent control plane / agent workflow governance / approval / audit / checkpoint / tool permission / registry
```

## 5. 查询限额

```text
每日最多查询次数：1
每次最多结果：10
```

## 6. 每日调研产物

每次任务必须输出：

```text
artifact.json
artifact.md
codex_evaluation.json
backlog_candidate.json
audit.jsonl
```

真实联网执行后还应输出：

```text
tool_result.json
tool_result_summary.md
source_evidence.json
cache_record.json
observability_record.json
```

## 7. 禁止事项

每日调研不允许：

1. 自动生成 executable task_plan。
2. 自动修改代码。
3. 自动进入 proposal。
4. 自动启用新 Skill / tool / executor。
5. 自动把候选项标记为 accepted。

## 8. 注册结论

V1.6.12 的查询流程可以注册为 `architecture_self_upgrade_daily` 的真实联网候选模板。

默认状态是：

```text
real_tool_request
```

也就是每天只生成联网请求，等待用户审批；并未启用每日真实联网。
