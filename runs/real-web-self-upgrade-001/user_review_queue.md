# V1.6.12 用户审核队列

本文件用于让用户逐条审核真实 `web_search` 自升级试跑产生的 5 个 backlog candidate。

所有 candidate 当前状态都是：

```text
candidate_only
blocked_from_execution = true
requires_user_approval = true
```

可选决策只有：

```text
accept_to_backlog
defer
reject
needs_more_evidence
```

不得选择 `execute_now`、`generate_task_plan_now`、`auto_apply` 或 `auto_merge`。

## 1. Agent session audit 标准化

candidate_id: `real-web-self-upgrade-001-candidate-001`

summary: 统一 agent session、tool request、approval、artifact、evaluation、task envelope 的 audit 字段，便于回放和工作台展示。

source_refs:

- https://www.autodevops.ai/
- https://xians.ai/
- https://www.firstops.dev/

evidence_level: medium

risk_level: medium

expected_benefit: 提升 checkpoint / audit replay、task acquisition、tool request、artifact review 之间的可追溯性。

possible_cost: 需要整理 schema、历史 runs 字段映射和兼容旧记录。

status: candidate_only

recommended_decision: `accept_to_backlog`

available_user_decisions:

- `accept_to_backlog`
- `defer`
- `reject`
- `needs_more_evidence`

说明：这个候选与当前控制层已有 audit / checkpoint 直接相关，适合作为 backlog，但仍不能直接执行。

## 2. Project-level tool / MCP allowlist registry

candidate_id: `real-web-self-upgrade-001-candidate-002`

summary: 为每个项目建立 tool / MCP allowlist 和 deny / ask 策略视图，减少跨项目工具误用。

source_refs:

- https://www.governsai.com/
- https://aberon.ai/
- https://operatorboard.dev/

evidence_level: medium

risk_level: high

expected_benefit: 让 control_layer、bytedance_comp、jiyuju 等项目拥有隔离的工具权限和工具来源策略。

possible_cost: 会触及 permission、tool registry、project profile 和 approval gate，必须做高风险审查。

status: candidate_only

recommended_decision: `needs_more_evidence`

available_user_decisions:

- `accept_to_backlog`
- `defer`
- `reject`
- `needs_more_evidence`

说明：方向重要，但涉及权限治理。可以接受进入 backlog，也可以先要求更多证据；无论如何都不能直接实现。

## 3. Agent activity workbench card

candidate_id: `real-web-self-upgrade-001-candidate-003`

summary: 在工作台展示 agent 活动、工具请求、审批状态、拒绝原因、artifact 和证据等级。

source_refs:

- https://operatorboard.dev/
- https://xians.ai/
- https://cordum.io/

evidence_level: medium

risk_level: medium

expected_benefit: 提升用户对控制层活动、待审核事项和阻断原因的可见性。

possible_cost: 需要改工作台 UI 或后端接口，可能分散当前对审计和工具边界的注意力。

status: candidate_only

recommended_decision: `defer`

available_user_decisions:

- `accept_to_backlog`
- `defer`
- `reject`
- `needs_more_evidence`

说明：有用，但偏展示层。建议等审计字段和工具边界更稳定后再推进。

## 4. Governance policy views

candidate_id: `real-web-self-upgrade-001-candidate-004`

summary: 把 approval、permission、tool scope、denied action、auth health、Skill review-only 状态组织成可审核视图。

source_refs:

- https://intellios.app/
- https://www.governsai.com/
- https://aberon.ai/

evidence_level: medium

risk_level: medium

expected_benefit: 让用户更容易理解哪些策略在阻断、等待审批或允许继续。

possible_cost: 会增加治理文档和视图复杂度，可能与现有 runbook / ledger 重叠。

status: candidate_only

recommended_decision: `defer`

available_user_decisions:

- `accept_to_backlog`
- `defer`
- `reject`
- `needs_more_evidence`

说明：方向正确，但当前已有 permission policy、tool matrix、evolution ledger，可暂缓。

## 5. Daily research source evidence quality gate

candidate_id: `real-web-self-upgrade-001-candidate-005`

summary: 在 daily research 进入 artifact 前增加来源类型、freshness、confidence、unsupported_claims 和 human review 标记的强制校验。

source_refs:

- https://cordum.io/
- https://www.occp.ai/
- https://agentoven.dev/

evidence_level: medium

risk_level: medium

expected_benefit: 防止真实联网结果污染 backlog，明确事实、推断、建议和证据缺口。

possible_cost: 需要扩展 daily_research、source evidence schema 和 artifact validation。

status: candidate_only

recommended_decision: `accept_to_backlog`

available_user_decisions:

- `accept_to_backlog`
- `defer`
- `reject`
- `needs_more_evidence`

说明：这个候选与 RC-4 / RC-5 自升级闭环强相关，适合进入 backlog 等待 proposal 草案。

## 审核提醒

即使用户选择 `accept_to_backlog`，也只代表进入 backlog。后续仍需：

```text
backlog -> proposal -> user approval -> draft task_plan -> task_plan review -> execution approval
```

本文件没有生成 proposal，也没有生成 executable task_plan。
