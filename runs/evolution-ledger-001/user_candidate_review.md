# V1.6.14 架构候选项用户审核

本文件用于审核 V1.6.12 真实 web_search 产生的 5 个 architecture backlog candidate。

可选决策仅限：

```text
accept_to_backlog
defer
reject
needs_more_evidence
```

禁止决策：`implement_now`、`generate_task_plan_now`、`auto_apply`、`auto_merge`。

## 1. Agent session audit 标准化

- candidate_id: `real-web-self-upgrade-001-candidate-001`
- backlog_id: `arch-backlog-20260521-001`
- evidence_level: `medium`
- risk_level: `medium`
- implementation_cost: `medium`
- coupling_risk: `medium`
- recommended_decision: `accept_to_backlog`
- user_decision: `accept_to_backlog`

summary: 统一 agent session、tool request、approval、artifact、evaluation、task envelope 的审计字段和回放线索。

expected_benefit: 直接增强 task_intake、task_dispatcher、audit、checkpoint 的证据链稳定性。

recommendation_reason: 价值高、风险中等，可先从文档和 schema 开始，不直接改执行逻辑。

source_refs:
- https://www.autodevops.ai/
- https://xians.ai/
- https://www.firstops.dev/

## 2. Project-level tool / MCP allowlist registry

- candidate_id: `real-web-self-upgrade-001-candidate-002`
- backlog_id: `arch-backlog-20260521-002`
- evidence_level: `medium`
- risk_level: `high`
- implementation_cost: `medium`
- coupling_risk: `high`
- recommended_decision: `accept_to_backlog`
- user_decision: `accept_to_backlog`

summary: 为不同项目维护工具 / MCP allowlist，隔离 project_profile、permission_policy 和 tool_source_registry 的项目级使用边界。

expected_benefit: 提升多项目工具隔离能力，降低工具权限跨项目污染风险。

recommendation_reason: 与现有 profile、permission、tool registry 高度相关，但实现前必须拆小任务并审批。

source_refs:
- https://www.governsai.com/
- https://aberon.ai/
- https://operatorboard.dev/

## 3. Agent activity workbench card

- candidate_id: `real-web-self-upgrade-001-candidate-003`
- backlog_id: `arch-backlog-20260521-003`
- evidence_level: `medium`
- risk_level: `medium`
- implementation_cost: `medium`
- coupling_risk: `medium`
- recommended_decision: `defer`
- user_decision: `defer`

summary: 在工作台展示 agent activity、tool request、artifact、backlog 与审核状态。

expected_benefit: 提升用户可见性，减少控制层状态分散在多个 JSON/MD 文件中的摩擦。

recommendation_reason: 有用但偏 UI / 可视化，优先级低于审计和工具 allowlist。

source_refs:
- https://operatorboard.dev/
- https://xians.ai/
- https://cordum.io/

## 4. Governance policy views

- candidate_id: `real-web-self-upgrade-001-candidate-004`
- backlog_id: `arch-backlog-20260521-004`
- evidence_level: `medium`
- risk_level: `medium`
- implementation_cost: `medium`
- coupling_risk: `medium`
- recommended_decision: `defer`
- user_decision: `defer`

summary: 把 approval、permission、tool scope、denied action、auth health、Skill review-only 状态组织成可审核视图。

expected_benefit: 让治理策略更容易被用户审核和解释。

recommendation_reason: 有价值，但会增加治理文档复杂度，可等 bytedance_comp 稳定后再做。

source_refs:
- https://intellios.app/
- https://www.governsai.com/
- https://aberon.ai/

## 5. Daily research source evidence quality gate

- candidate_id: `real-web-self-upgrade-001-candidate-005`
- backlog_id: `arch-backlog-20260521-005`
- evidence_level: `medium`
- risk_level: `medium`
- implementation_cost: `low`
- coupling_risk: `medium`
- recommended_decision: `accept_to_backlog`
- user_decision: `accept_to_backlog`

summary: 强化 daily research 的 evidence_level、freshness、confidence、unsupported_claims 和 human review 闸门。

expected_benefit: 防止真实联网结果污染 backlog，强化 RC-4 / RC-5 自升级闭环。

recommendation_reason: 与真实工具、自升级、artifact review 强相关，适合优先进入 backlog。

source_refs:
- https://cordum.io/
- https://www.occp.ai/
- https://agentoven.dev/
