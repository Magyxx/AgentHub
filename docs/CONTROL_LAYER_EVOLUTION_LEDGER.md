# 控制层架构演进总账

## 1. 总账目标

这份总账用于记录本地多智能体控制层从项目接入、Skill 治理、权限红队、任务获取、真实工具接入到自升级调研的演进过程。

它解决三个问题：

1. 某个能力为什么要做，来源是什么。
2. 它什么时候从 research artifact 进入 candidate、backlog、proposal、task_plan 或 implementation。
3. 它是否经过用户审批、是否修改了文件、是否有测试证据、是否适合发布快照。

## 2. 总账链路图

```text
Control Layer Evolution Ledger
├─ Daily Research Runs
│  ├─ artifact
│  ├─ codex_evaluation
│  └─ backlog_candidate
├─ Architecture Backlog
│  ├─ evidence
│  ├─ codex_decision
│  ├─ user_decision
│  └─ current_status
├─ Proposals
│  ├─ source_candidate
│  ├─ risk_level
│  ├─ approval_required
│  └─ user_approval
├─ Task Plans
│  ├─ source_proposal
│  ├─ allowed_files
│  ├─ executor
│  └─ success_criteria
├─ Implementations
│  ├─ changed_files
│  ├─ checkpoint
│  ├─ audit
│  ├─ tests
│  └─ result
└─ Release Snapshots
   ├─ version
   ├─ git_branch
   ├─ commit_candidate
   ├─ tag_candidate
   ├─ included_changes
   ├─ excluded_changes
   └─ user_approval_status
```

禁止链路：

```text
daily_research artifact -> executable task_plan
backlog candidate -> implementation
task_plan without user approval -> implementation
implementation without checkpoint/audit -> release
release snapshot -> automatic push
```

## 3. 当前 RC 版本历史

| 版本 | 主题 | 状态 |
| --- | --- | --- |
| RC-1 | maturity gate / project onboarding | passed |
| RC-2 | review-only Skill / permission red team / checkpoint replay | passed |
| RC-3 | task acquisition / queue / claim / retry / audit | passed |
| RC-4 | real tool integration gate / cache / source evidence / observability | passed |
| RC-4.1 | connector auth health gate | passed |
| RC-4.2 | GitHub tool source split | passed |
| RC-5 candidate | real web self-upgrade search run | candidate |

RC-5 目前只能标记为 candidate。V1.6.12 已经完成真实 `web_search` 小样本，但候选项仍只是 backlog candidate，需要用户审核。

## 4. 每日调研记录

当前已支持：

```text
architecture_self_upgrade_daily
ai_breakthrough_daily
```

`architecture_self_upgrade_daily` 已注册真实联网候选模板：

```text
default_mode = real_tool_request
default_tool = web_search
max_queries_per_day = 1
max_results_per_query = 10
```

默认不会自动真实联网。每日真实联网必须经过逐次审批，除非用户之后单独批准 recurring approval policy。

## 5. Artifact / Evaluation / Candidate 状态

V1.6.12 产物：

```text
runs/real-web-self-upgrade-001/tool_result.json
runs/real-web-self-upgrade-001/source_evidence.json
runs/real-web-self-upgrade-001/research_artifact.json
runs/real-web-self-upgrade-001/codex_evaluation.json
runs/real-web-self-upgrade-001/backlog_candidate.json
```

Codex evaluation:

```text
decision = partially_accept
risk_level = medium
recommended_next_action = create_backlog
requires_user_approval = true
```

## 6. 进入 Architecture Backlog 的候选项

V1.6.13 已将 5 个候选项导入 architecture_backlog，状态均为 `pending_user_review`：

1. Agent session audit 标准化。
2. Project-level tool / MCP allowlist registry。
3. Agent activity workbench card。
4. Governance policy views。
5. Daily research source evidence quality gate。

## 7. 用户采纳状态

当前没有任何 V1.6.12 候选项被用户批准实现。进入 backlog 只表示进入审核队列，不等于实现。

## 8. 真正实现的能力

已经实现并通过测试的控制层能力包括：

1. Project onboarding gate。
2. Architecture backlog JSONL。
3. Artifact review CLI / 后端入口。
4. Daily research dry-run / real-tool gate。
5. Skill governance 和 Level 1 review-only。
6. Task acquisition / dispatcher / claim / retry。
7. Tool source registry / cache / dedup / source evidence / observability。
8. Connector auth health gate。
9. GitHub tool source split。
10. Tool request inbox。

## 9. 测试通过情况

当前最近一次全量测试：

```text
python -m unittest discover -s tests
152 tests OK
```

## 10. 暂缓或拒绝项

暂缓：

1. LangGraph。
2. Redis / RQ / Celery / Temporal。
3. Postgres。
4. OpenHands Docker Runtime。
5. Claude Code executor。
6. OpenCode executor。
7. 外部 Skill 自动安装。
8. Skill business execution。
9. GitHub public search，直到 auth health 恢复。

## 11. 当前模块替换状态

低耦合替换点已经通过测试：

1. executor_registry。
2. model_registry。
3. tool_registry。
4. skill_backlog / skill_registry。
5. project profile / constraints / permission / templates。
6. HookEngine。

新增能力必须通过 registry / permission / hook / checkpoint / audit 接入，不得硬改核心调度图。

## 12. 当前 Skill 启用状态

Level 1 review-only 可用，但 business execution 仍禁止。

Skill 不允许：

```text
execute
call_executor
approve
modify_business_code
generate_executable_task_plan
```

## 13. 当前工具源状态

| Tool source | 状态 |
| --- | --- |
| github_search | deprecated |
| github_public_search | expired / blocked |
| github_repo_read | unknown / request gate only |
| github_pr_review | disabled |
| github_action_codex | disabled |
| web_search | 可生成 real_tool_request；真实执行需用户 approve_once |

## 14. 当前业务项目状态

### bytedance_comp

已完成 shadow onboarding、范围文档、技术方案、演示路径、API / Agent Schema 文档。当前不进入业务执行，等待赛题评分标准和用户审批。

### jiyuju

已完成 shadow onboarding、MVP 约束文档、路径确认、database schema 文档任务。仍不允许直接完整执行 MVP。

## 15. GitHub / Release Snapshot 规则

重大节点前必须生成 release snapshot：

```text
python -m orchestrator.release_snapshot prepare --version rc-5-candidate
```

release snapshot 只生成清单，不自动：

```text
git add
git commit
git tag
git push
create GitHub release
```

这些动作必须另起高风险审批任务。
