# Current Control Layer Status

## 当前版本

```text
RC-4.2 / RC-5 candidate
```

RC-4.2 已通过。RC-5 仍标记为 candidate，因为 V1.6.12 的真实联网自升级结果已经完成评估和用户候选决策落账，但尚未进入 proposal、task_plan、implementation 或 release。

## 真实联网自升级样例

已完成一次用户 `approve_once` 的真实 `web_search` 小样本：

```text
runs/real-web-self-upgrade-001
```

产物包括：

- `tool_result.json`
- `source_evidence.json`
- `cache_record.json`
- `observability_record.json`
- `research_artifact.md`
- `codex_evaluation.json`
- `backlog_candidate.json`
- `source_deep_dive.md`
- `candidate_deep_review.md`
- `adoption_fit_scorecard.md`
- `user_learning_guide.md`
- `review_decision_guide.md`

该样例证明真实 `web_search` 可以进入 artifact / evaluation / candidate / user review 链路，但仍不能直接生成 proposal 或 executable task_plan。

## 用户候选决策状态

V1.6.14 已完成用户审核决策落账。

已接受进入 backlog：

- Agent session audit 标准化
- Project-level tool / MCP allowlist registry
- Daily research source evidence quality gate

已暂缓：

- Agent activity workbench card
- Governance policy views

这些决策只更新 backlog / adoption / ledger 状态，不代表实现、发布或执行。

## 每日调研自动化

`architecture_self_upgrade_daily` 已注册真实联网候选模板。

默认模式：

```text
real_tool_request
```

每日真实联网尚未全自动启用。Recurring approval policy 仍是 draft。每次真实工具执行仍需用户单独审批，除非未来另行批准 recurring policy。

## Skill 当前状态

Level 1 review-only Skill 可用于审查，但 business execution 仍然禁止。

Skill 不允许：

```text
execute
call_executor
approve
modify_business_code
generate_executable_task_plan
```

## Tool 当前状态

| Tool source | 状态 |
| --- | --- |
| web_search | 可通过 approve_once 运行 |
| github_search | deprecated |
| github_public_search | expired / blocked |
| github_repo_read | unknown / request gate only |
| github_pr_review | disabled |
| github_action_codex | disabled |

## Task Acquisition 当前状态

RC-3 已通过。任务可以从 user request、approved task plan、approved proposal、daily research、workbench action、retry 六类来源进入 dry-run / mock 调度链路。

未经审批的 artifact、proposal、candidate 不允许进入 executable task_plan。

## bytedance_comp 当前状态

已完成项目接入和文档准备。当前等待评分标准和用户审批，不执行完整业务开发，不自动提交比赛作品。

## jiyuju 当前状态

已完成影子接入、MVP 边界文档、路径确认和 database schema 文档任务。仍不允许直接完整执行 MVP。

## GitHub / Release Snapshot 状态

当前准备上传的是控制层 checkpoint 分支：

```text
checkpoint/control-layer-rc5-candidate
```

上传前必须满足：

- release snapshot 已更新
- sensitive file scan 通过
- business repo isolation check 通过
- 所有测试通过
- staged sensitive scan 通过
- 仅 push checkpoint 分支

禁止：

- push main
- create tag
- create GitHub release
- 提交 `.env`、token、credential、private 文件

## 下一步建议

1. 完成 RC-5 candidate release snapshot 和上传前预检。
2. 测试全部通过后，才允许暂存、commit 和 push checkpoint 分支。
3. 后续如要推进 accepted backlog candidate，必须另起 proposal 草案任务，不能直接实现。
