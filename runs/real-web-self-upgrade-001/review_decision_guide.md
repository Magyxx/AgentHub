# V1.6.12 用户审核决策指南

本指南帮助用户对 5 个 backlog candidate 做决策。这里的建议不代表自动执行，也不会生成 proposal 或 task_plan。

## 建议决策 JSON

用户如果认可本轮建议，可以复制以下 JSON 作为后续显式决策输入：

```json
{
  "agent_session_audit_standardization": "accept_to_backlog",
  "project_tool_mcp_allowlist_registry": "accept_to_backlog",
  "agent_activity_workbench_card": "defer",
  "governance_policy_views": "defer",
  "daily_research_source_evidence_quality_gate": "accept_to_backlog"
}
```

注意：这只是建议，不代表自动执行。即使选择 `accept_to_backlog`，也只表示进入 backlog；后续仍需要 proposal、用户审批、draft task_plan、评审和执行审批。

## Agent session audit 标准化

推荐决策: `accept_to_backlog`

如果 accept_to_backlog，下一步应该生成 proposal 草案，范围限制在 docs/schema/report_only，说明 audit event 字段、历史 runs 兼容方式和红队场景。

如果 defer，建议在下一次出现 audit 回放困难或工作台状态不清时重新评估。

如果 needs_more_evidence，建议继续调研 agent audit event schema、coding agent activity ledger、task provenance。

如果 reject，理由只能是当前已有 audit 足够稳定，短期不需要统一字段。但这会让后续工作台和 release snapshot 的证据链继续分散。

## Project-level tool / MCP allowlist registry

推荐决策: `accept_to_backlog`

如果 accept_to_backlog，下一步应该先做 schema 和 dry-run 策略矩阵，明确不同项目可请求哪些 tool source，不允许直接启用工具。

如果 defer，建议等 bytedance_comp 正式开发中出现多工具协作需求时再看。

如果 needs_more_evidence，建议继续调研 MCP allowlist、tool permission policy、project-scoped agent permissions。

如果 reject，理由可能是当前全局 permission 已经够用。但随着真实工具和多个业务项目增加，这个风险会重新出现。

## Agent activity workbench card

推荐决策: `defer`

如果 accept_to_backlog，下一步只能做只读卡片原型或 markdown preview，不允许一键执行。

如果 defer，建议等 audit 标准化和 source evidence quality gate 完成后再推进，这样 UI 不会建立在不稳定字段上。

如果 needs_more_evidence，建议调研 human-governed agent operations UI、approval inbox patterns、agent activity timeline。

如果 reject，表示当前用户愿意继续通过文件和 CLI 审核，不需要工作台展示。

## Governance policy views

推荐决策: `defer`

如果 accept_to_backlog，下一步应只做只读 policy snapshot，不做实时 dashboard，不做自动决策。

如果 defer，建议在 Skill、tool source、permission policy 数量继续增加后再评估。

如果 needs_more_evidence，建议调研 policy-as-code UI、approval policy views、governance explainability。

如果 reject，理由可能是当前已有 runbook、matrix、ledger 足够使用。

## Daily research source evidence quality gate

推荐决策: `accept_to_backlog`

如果 accept_to_backlog，下一步应该生成 proposal 草案，先做 schema validation 和 dry-run report，阻止 dry_run 标 high evidence、missing source_ref、failed tool call missing failure_reason 等明显问题。

如果 defer，真实联网调研仍可继续，但每轮都需要人工更仔细地辨别证据质量。

如果 needs_more_evidence，建议继续调研 evidence scoring、research artifact schema、source reliability ranking。

如果 reject，说明用户愿意暂时依赖人工阅读 source_evidence，但这会降低 daily research 自动化质量。

## 推荐审核顺序

1. Daily research source evidence quality gate
2. Agent session audit 标准化
3. Project-level tool / MCP allowlist registry
4. Agent activity workbench card
5. Governance policy views

这个顺序的理由是：先保护真实联网研究质量，再统一审计，再收紧项目工具边界，最后做展示层和治理视图。
