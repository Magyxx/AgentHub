# 控制层完整架构蓝图

本项目的目标不是快速做出一个新的聊天产品，而是搭建一个可长期演进的本地多智能体控制层。DeepSeek Pro、消息卡片、每日调研、前端工作台都属于这个控制层的一部分：它们服务于架构治理、研究沉淀、任务执行和人工审批，不应被误解为某个业务产品的运行时角色或功能页面。

## 来自 bytedance_comp 的纠偏

`bytedance_comp` 中已经明确过一条边界：外部 DeepSeek Pro 工作者只能作为 Codex 的研发辅助层存在，不能自动混入业务产品运行时。

本仓库继承这条规则：

- 长期 DeepSeek Pro 是研究员和评估输入源，不是业务产品角色。
- 前端工作台是操作台和可观测界面，不是最终产品页面。
- 每日调研、自我升级和 AI 技术突破文档只能生成 artifact、评估和 backlog，不能自动修改代码。
- 任何“采用建议”都必须经过 Codex 评估和用户审批，再进入短期 executor 任务。
- 删除角色或清空记忆必须是显式动作，长期记忆默认保留。

## 五个平面

### 1. 用户与 Codex 治理平面

职责：

- 接收用户意图和长期方向。
- 判断任务属于研究、执行、评估、审批还是维护。
- 对 DeepSeek Pro 报告做二次评估。
- 生成采用、部分采用、暂缓、弃用的判断。
- 把通过审核的建议转成 task plan。
- 保留人工审批边界。

关键模块：

- `orchestrator.runner`
- `orchestrator.approval_store`
- `orchestrator.audit`
- `schemas/approval_request.schema.json`
- `schemas/task_plan.schema.json`

### 2. 长期 DeepSeek Pro 研究平面

职责：

- 保存长期角色、私聊历史、摘要记忆和研究 artifact。
- 支持单个或多个 Pro 同时接收任务。
- 允许 Pro 提出工具调用请求，但工具由宿主执行。
- 把研究结果保存成可复查文档。
- 给 Codex 提供评估材料，而不是直接进入实现。

关键模块：

- `orchestrator.pro_agents`
- `orchestrator.pro_agent_cli`
- `orchestrator.pro_agent_workbench`
- `orchestrator.external_tools`
- `runs/pro_agents/pro_agents.db`

核心表：

- `pro_agent_roles`
- `pro_agent_messages`
- `pro_agent_memory`
- `pro_agent_artifacts`

默认角色只是控制层研究员：

- `similar_project_scout`
- `young_ux_scout`
- `persona_scout`
- `ai_tech_scout`
- `architecture_self_upgrade_scout`
- `ai_breakthrough_scout`

### 3. 短期执行平面

职责：

- 执行一次性工程任务。
- 按任务复杂度路由到 Codex、DeepSeek Pro worker、DeepSeek Flash、Aider、Script Worker 或 OpenHands。
- 使用 `allowed_files`、文件锁、worktree、结果 schema 和审批约束控制风险。
- 保持短期 executor 无长期人格和长期记忆。

关键模块：

- `orchestrator.planner`
- `orchestrator.job_queue`
- `orchestrator.graph`
- `orchestrator.file_locks`
- `orchestrator.results`
- `orchestrator.executors.*`

重要边界：

- 短期 executor 可以调用 DeepSeek Pro 模型，但这不等于长期 Pro 研究员。
- 短期 executor 不读取 `pro_agent_memory`。
- 长期 Pro 研究员不会自动生成或执行 task plan。

### 4. 能力与工具平面

职责：

- 提供 GitHub、网页、Hacker News、arXiv、MCP-style server、项目环境、数据库只读等宿主能力。
- 对工具参数、来源、截断、失败和审批要求做审计。
- 把真实工具返回交给 DeepSeek Pro 或 Codex，避免模型假装已联网。

关键模块：

- `orchestrator.external_tools`
- `mcp_servers/common.py`
- `mcp_servers/project_env`
- `mcp_servers/db_read`
- `mcp_servers/feishu`

工具调用原则：

- DeepSeek Pro 只能请求工具，不能自行联网。
- 宿主执行工具并记录结果。
- Pro 报告必须区分事实、推断和建议。
- Codex 评估必须指出证据缺口。

### 5. 前端操作台平面

职责：

- 让用户直接和长期 Pro 沟通。
- 显示本轮调用了哪些 Pro。
- 以消息卡片展示 Pro 回复、工具结果、今日调研、AI 技术突破文档和 artifact。
- 提供查看对话、查看文档、运行闭环和调试工具的入口。

重要边界：

- 工作台只展示控制层事件和研究产物。
- 工作台不是业务产品页面。
- 消息卡片只是事件和 artifact 的可视化形式。
- UI 设计优先服务可审计、可追踪、可审核，而不是包装成成品应用。

## 标准工作流

```text
用户长期方向
  -> Codex 判断任务类型
  -> 长期 Pro 研究员接收研究任务
  -> Pro 提出工具需求
  -> 宿主执行 GitHub / HN / arXiv / URL / MCP 工具
  -> Pro 基于真实返回生成报告
  -> 保存 artifact 和对话记忆
  -> Codex 生成评估报告
  -> 用户审核
  -> 通过后进入 backlog 或 task plan
  -> 短期 executor 执行
  -> 测试 / 审计 / 审批
  -> 合并或归档
```

## 每日调研闭环

### 架构自我升级

每日由 `architecture_self_upgrade_scout` 检索 GitHub、程序员社区和相关架构实践，输出：

- 可学习脚本或功能。
- 来源证据和成熟度判断。
- 当前架构落点。
- 风险和不适合照搬点。
- Codex 评估。
- 待用户审核的候选 backlog。

该闭环不能自动修改仓库代码。

### AI 技术突破学习文档

每日由 `ai_breakthrough_scout` 检索 AI 技术领域的新论文、项目和社区讨论，输出：

- 今日重点。
- 技术原理。
- 为什么重要。
- 风险和数据缺口。
- 学习路线。
- Codex 学习价值评估。

该闭环服务于用户学习，不自动转成实现任务。

## Claude Code / OpenCode 借鉴后的落地

外部报告建议学习 Claude Code / OpenCode 的公开机制，但不复制任何泄露源码，也不让它们替代本控制层。当前已经按“先契约、再实现替换”的原则落地第一批架构中间层。

已补齐的契约：

- `schemas/permission_policy.schema.json`：权限策略契约，表达 read/edit/bash/mcp/external_directory 的 allow / ask / deny。
- `schemas/tool_request.schema.json`：长期 Pro 请求宿主工具时的结构化契约。
- `schemas/research_artifact.schema.json`：研究产物契约，要求来源摘要、证据等级和创建时间。
- `schemas/codex_evaluation.schema.json`：Codex 对研究产物的评估契约。
- `schemas/backlog_proposal.schema.json`：从研究产物进入 backlog 的候选项契约。
- `schemas/hook_event.schema.json`：治理 hook 事件契约。

已补齐的控制层模块：

- `orchestrator.permissions.PermissionEngine`：在 prompt 外执行权限判断，默认拒绝 `.env`，默认拒绝编辑 `allowed_files` 外文件，对 DB write / merge / 飞书总表提交保持 ask。
- `orchestrator.registries.executor_registry`：默认 executor pool 从 registry 创建，后续新增 Claude Code / OpenCode executor 不需要改调度图。
- `orchestrator.registries.model_registry`：模型 profile 独立于 executor 名称，避免把 DeepSeek/GPT/Claude/Qwen 写死进任务图。
- `orchestrator.registries.tool_registry`：工具按 agent、风险、上下文成本和加载策略注册，避免一次性把所有工具塞给所有 Pro。
- `orchestrator.proposals`：建立 `artifact -> Codex evaluation -> backlog proposal -> user approval -> task_plan` 的强制链路。
- `orchestrator.checkpoints.CheckpointStore`：为 `runs/<request_id>/tasks/<task_id>/` 保存任务输入、执行结果和变更快照。
- `orchestrator.hooks.HookEngine`：提供 PreToolRequest / PostExecutorFinish / RunStop 等治理扩展点。

已接入的兼容改动：

- `LocalProjectGraph` 的默认执行器池改为由 `default_executor_registry()` 创建。
- `orchestrator.runner.run_plan()` 为每次运行创建 task checkpoint store。
- `projects/jiyuju/permission_policy.json` 作为项目级权限策略示例接入 `project_profile.json`。

仍然暂缓的替换：

- 不直接替换 LangGraph。
- 不直接接 Redis/RQ 或 Postgres。
- 不直接完整接 OpenHands Docker Runtime。
- 不直接接 Claude Code / OpenCode executor。
- 不让长期 DeepSeek Pro 自动改代码或直接生成可执行 task plan。

## 待补齐的架构能力

P0：

- 建立 `architecture_backlog` 文档或表，记录每份 Pro artifact 的采纳状态。
- 将现有 Pro artifact 存储升级到 `research_artifact -> codex_evaluation -> backlog_proposal` 契约。
- 在工作台把每日调研结果作为“待审核消息卡片”固定展示。
- 为自我升级报告生成稳定评估模板。

P1：

- 把长期 Pro 角色定义从代码种子迁移到 profile 文件。
- 把每日调研任务接入更明确的 research job queue。
- 增加工具调用缓存和来源去重。
- 增加模型调用成本、失败率和响应时长统计。

P2：

- 用真实 MCP Python SDK 替换本地 JSON-RPC 包装。
- 用 LangGraph checkpoint 替换当前本地图执行骨架。
- 用 Redis/RQ 或 Postgres 替换本地 SQLite 队列和状态库。
- 引入更完整的权限策略引擎。

## 禁止跨越的边界

- 不把长期 Pro 自动注册成业务产品角色。
- 不把外部研究员输出直接写进产品方案或代码。
- 不让 DeepSeek Pro 自动运行远端脚本。
- 不把社区热度当作已验证事实。
- 不为了展示效果优先做 UI，而跳过状态、审计、审批和数据契约。
- 不把之前业务项目的具体目标带入本仓库核心架构。

这份蓝图是后续改动的优先级依据：先补架构契约、状态流和治理闭环，再做工作台体验增强。
