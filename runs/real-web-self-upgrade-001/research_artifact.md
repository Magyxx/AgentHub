# 控制层自升级真实联网调研：agent control plane / workflow governance

## 今日重点发现

一次 approved `web_search` 返回了 10 条公开结果，主题集中在 agent control plane、human approval、policy enforcement、audit trail、tool control、registry、observability、cost / usage tracking 等方向。

## 与当前控制层的对应关系

当前控制层已经具备这些方向的基础：

- registry: tool / model / executor / skill / project
- approval: approve_once、user approval、proposal gate
- audit: audit.jsonl、checkpoint replay
- tool control: auth health gate、tool source split、request inbox
- observability: tool result cache、source evidence、tool observability
- task flow: task acquisition、queue、claim、retry

## 可学习能力

- agent session audit 标准化
- project-level tool / MCP allowlist registry
- agent activity workbench card
- governance policy views
- daily research source evidence quality gate

## 不适合照搬内容

- 不直接引入重型 control plane 框架
- 不接 LangGraph / Redis / Postgres / OpenHands
- 不提前做企业 RBAC、加密签署或复杂身份体系
- 不把产品页面的宣传当作技术事实

## 证据缺口

- 未 inspect 源码
- 未 clone 仓库
- 未深入阅读架构文档
- 未验证产品实现质量
- 未验证社区采用或生产可靠性

## 建议进入 backlog 的候选项

1. agent session audit 标准化
2. project-level tool / MCP allowlist registry
3. agent activity workbench card
4. governance policy views
5. daily research source evidence quality gate

## 边界声明

本 artifact 不能直接生成可执行 task_plan。任何采纳都必须经过 Codex evaluation、backlog proposal、user approval，再进入 draft task_plan。
