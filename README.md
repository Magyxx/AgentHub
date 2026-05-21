# 多智能体本地工程架构

这个仓库是一个本地优先的多智能体工程系统骨架：

> Codex 做调用入口 / 工程经理 / 代码智能体，LangGraph 做确定性调度状态机，执行层使用 Executor Pool，MCP 只做能力协议，不做安全边界。

当前 DeepSeek Pro、消息卡片、每日调研和前端工作台都属于控制层架构，不是要快速包装出的业务产品。完整边界和治理蓝图见：[docs/control_layer_architecture.md](docs/control_layer_architecture.md)。

## 现在这些文件是做什么的

- `orchestrator/`：调度核心。负责需求进入、任务拆分、执行器路由、文件锁、状态保存、审计事件。
- `orchestrator/executors/`：执行器池。现在已经预留 `Codex exec`、`Aider`、`OpenHands Docker`、`Script Worker` 四类执行器。
- `mcp_servers/`：MCP 能力层骨架。V1 先放 `project_env`、`db_read`、`feishu` 三个能力模块。
- `schemas/`：结构化契约。约束任务输入和执行器输出，避免 Agent 随意返回文本。
- `prompts/`：规划、执行、审查提示词模板。
- `.codex/`：项目级 Codex 配置和角色 Agent 配置。
- `tests/`：当前骨架的最小测试。
- `docs/版本状态.md`：记录当前版本已经做到什么、还没做到什么、怎么验证。
- `docs/路线图.md`：记录下一步要增加的功能。
- `projects/`：多项目复用入口，每个项目有 profile、constraints 和 task templates。
- `workspaces/`：双开工作区配置，例如同时打开控制层和 zdh 业务项目。

## 当前版本

当前版本是 `V1.4`。这是项目接入试运行版：在本地可运行内核基础上，补齐 Project Onboarding Checklist、项目级 permission policy、registry 切换点、长期 Pro 到 proposal 的审批链路、task checkpoint，以及吉鱼局影子模式接入计划。

已完成内容见：[docs/版本状态.md](docs/版本状态.md)

下一步计划见：[docs/路线图.md](docs/路线图.md)

## V1 已具备

- 本地可运行的调度流程。
- 任务结构化。
- 执行器池可插拔。
- 执行器结果必须通过统一校验。
- 每个任务有独立 worktree / branch 设计。
- 文件范围有锁，避免多个 Agent 同时改同一批文件。
- 执行器修改 `allowed_files` 之外文件时任务会被标记失败。
- MCP 能力按权限拆开。
- 高风险动作进入人工审批。
- 所有关键动作可审计。
- 同一批次内可以并发执行。
- 失败任务可以按 `max_retries` 重试。
- merge、飞书总表提交等高风险动作会生成 approval。
- Redis/RQ 不可用时有 SQLite Job Queue 作为本地队列替代。
- 换项目时优先新增 `projects/<project_id>/project_profile.json` 和 `task_templates/`，不改 orchestrator 内核。
- 最高级任务和关键节点审查路由到 `codex_exec`。
- 中坚任务池路由到 `deepseek_pro_1/2/3`，默认模型 `deepseek-v4-pro`。
- 最简单任务路由到 `deepseek_flash`，默认模型 `deepseek-v4-flash`。
- zdh 学术材料管理系统通过 `projects/zdh-academic-materials/` 接入，不复制、不移动原项目。
- 新增长期 DeepSeek Pro 角色控制层：支持角色注册表、长期记忆、单独私聊、对话记录查看、文档/产物查看、显式删除/清空记忆、并行研究派发、宿主工具调用、自我升级调研和本地私聊工作台。

## 推荐流程

```text
intake
  -> clarify_or_assume
  -> architect_plan
  -> split_tasks
  -> create_worktrees
  -> route_executors
  -> parallel_execute_tasks
  -> collect_results
  -> review_diffs
  -> run_integration_tests
  -> human_approval
  -> merge_to_main
  -> postmortem_and_memory
```

## 快速验证

当前 demo 只依赖 Python 标准库：

```powershell
python -m orchestrator.demo
```

运行一个真实任务计划：

```powershell
python -m orchestrator.runner --plan runs\example-request\task_plan.json
```

双开 zdh 学术材料管理系统：

```text
workspaces/multi-agent-plus-zdh.code-workspace
```

生成 zdh 双开盘点任务：

```powershell
python -m orchestrator.runner `
  --project-profile projects\zdh-academic-materials\project_profile.json `
  --template projects\zdh-academic-materials\task_templates\dual_open_inventory.json `
  --request-id zdh-dual-open-001 `
  --requirement "迁移 zdh 学术材料管理系统，实现双开" `
  --var scope=academic `
  --var scope_name=学术材料管理系统 `
  --write-plan-only `
  --output runs\zdh-dual-open-001\task_plan.json
```

启动 DeepSeek Pro 研究员私聊工作台：

```powershell
python -m orchestrator.pro_agent_workbench --port 8777
```

随后打开：

```text
http://127.0.0.1:8777/
```

工作台主区域是直接对话页：可以勾选一个或多个长期 DeepSeek Pro，发送后在同一条对话流里看到本轮调用了哪些 Pro、每个 Pro 的回复和生成的 artifact。
右侧可以把普通工具调用、今日调研结果、架构自我升级报告、AI 技术突破学习文档都追加为主对话流里的消息卡片。

运行竞品研究自动闭环：

```powershell
python -m orchestrator.pro_agent_cli workflow competitor-scout --max-workers 8
```

运行架构自我升级调研：

```powershell
python -m orchestrator.pro_agent_cli workflow self-upgrade-scout --max-workers 8
```

运行 AI 技术突破每日学习文档：

```powershell
python -m orchestrator.pro_agent_cli workflow ai-breakthrough-scout --max-workers 8
```

查看长期 Pro 对话和文档：

```powershell
python -m orchestrator.pro_agent_cli conversations
python -m orchestrator.pro_agent_cli today
python -m orchestrator.pro_agent_cli artifacts --limit 20
python -m orchestrator.pro_agent_cli artifact <artifact_id>
```

基于项目配置和模板生成任务计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\miniprogram_feature.json `
  --request-id jiyuju-report-001 `
  --requirement "给吉鱼局加一个举报商品功能" `
  --var feature=report `
  --var feature_name=举报商品 `
  --var page=goods-detail `
  --write-plan-only `
  --output runs\jiyuju-report-001\task_plan.json
```

生成 DeepSeek Flash 简单审查任务计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\low_level_review.json `
  --request-id jiyuju-report-review-001 `
  --requirement "生成举报商品审查草稿" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-review-001\task_plan.json
```

启用 DeepSeek：

```powershell
$env:DEEPSEEK_API_KEY="你的 key"
$env:DEEPSEEK_PRO_MODEL="deepseek-v4-pro"
$env:DEEPSEEK_FLASH_MODEL="deepseek-v4-flash"
```

生成 DeepSeek Pro 中坚任务池计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\mid_level_analysis.json `
  --request-id jiyuju-report-mid-001 `
  --requirement "分析举报商品功能" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-mid-001\task_plan.json
```

生成 Codex 关键节点审查计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\critical_codex_review.json `
  --request-id jiyuju-report-critical-001 `
  --requirement "关键节点审批" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-critical-001\task_plan.json
```

查看审批：

```powershell
python -m orchestrator.approval_cli --db runs/example-request/approvals.db list
```

运行测试：

```powershell
python -m unittest discover -s tests
```

## 后续生产化接入

V1.0 当前使用标准库本地实现，生产化时再接这些依赖：

- `langgraph`：持久化图执行、checkpoint、fan-out/fan-in、human interrupt。
- Redis + RQ / Celery / Arq：替换 SQLite Job Queue。
- Postgres：替换 SQLite 状态库和审批库。
- MCP Python SDK：真正的 STDIO / Streamable HTTP MCP server。
- Docker：OpenHands 和高风险 Codex 任务的执行隔离。

## 安全规则

- MCP server 按 read / write / high-risk 拆分。
- Agent 不直接拿真实 `.env`，只能通过工具拿脱敏摘要。
- DB 写入、迁移、飞书总表提交、merge、rollback 必须审批。
- 每个执行器和 MCP 调用都应该写审计日志。
- 每个任务一个 worktree 和 branch。
- `allowed_files` 有重叠的任务不能并发。
- 执行器输出必须符合 `schemas/executor_result.schema.json`。
