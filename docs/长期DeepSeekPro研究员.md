# 长期 DeepSeek Pro 角色层

本模块把“长期存在、可单独对话、可调用外部工具、可交付 Codex 评估”的 DeepSeek Pro 角色放进 `Muti-agent-Architecture` 控制层。

它不属于任何具体业务项目。之前做过的业务项目只通过短期任务计划进入 executor pool，不会影响这里的长期角色和记忆。

## 架构边界

- 长期角色层：`orchestrator.pro_agents`，负责角色注册、长期记忆、私聊历史、并行研究和宿主工具请求。
- 短期执行器层：`orchestrator.executors.deepseek_exec`，负责一次性 `deepseek_flash`、`deepseek_pro_1/2/3` 任务调用。
- 两层共用 DeepSeek provider，但状态隔离。短期 executor 不读取长期角色记忆，长期角色也不会自动进入任务计划。
- MCP/外部工具仍由宿主执行，DeepSeek Pro 只提出工具调用请求和参数。

## 角色注册表

长期角色保存在 SQLite：

```text
runs/pro_agents/pro_agents.db
```

核心表：

- `pro_agent_roles`：角色定义和是否启用。
- `pro_agent_messages`：该角色的私聊历史。
- `pro_agent_memory`：该角色的长期摘要记忆。
- `pro_agent_artifacts`：该角色产出的可复用研究结果。

默认会种下五个示例角色：

- `similar_project_scout`：竞品侦察 Pro
- `young_ux_scout`：年轻化体验 Pro
- `persona_scout`：人设雷达 Pro
- `ai_tech_scout`：AI 技术哨兵 Pro
- `architecture_self_upgrade_scout`：架构自我升级 Pro
- `ai_breakthrough_scout`：AI 突破解读 Pro

默认角色只是种子。你可以创建自己的长期角色；删除某个默认角色后，下次启动不会自动恢复它。

## 生命周期规则

- 角色和记忆默认长期保留。
- 只有显式执行 `delete` 或 `clear-memory` 才清理。
- `delete` 会停用角色，并清除它的私聊历史、长期记忆和产物。
- `clear-memory` 默认清除长期记忆和私聊历史，但保留角色定义。
- `clear-memory --keep-history` 只清除长期摘要记忆，保留原始私聊历史。

## 私聊入口

```powershell
python -m orchestrator.pro_agent_cli list

python -m orchestrator.pro_agent_cli create architecture_researcher `
  --name "架构研究 Pro" `
  --title "长期架构研究员" `
  --mission "长期研究多智能体架构演进、记忆层和工具层边界。" `
  --seed-memory "偏好：先从架构边界判断。" `
  --tool-hint codex_evaluation_handoff

python -m orchestrator.pro_agent_cli chat similar_project_scout `
  --message "继续研究 AI 角色群聊项目，先提出需要调用的工具。"

python -m orchestrator.pro_agent_cli history similar_project_scout

python -m orchestrator.pro_agent_cli conversations

python -m orchestrator.pro_agent_cli today

python -m orchestrator.pro_agent_cli artifacts --limit 20

python -m orchestrator.pro_agent_cli artifact <artifact_id>

python -m orchestrator.pro_agent_cli clear-memory architecture_researcher

python -m orchestrator.pro_agent_cli delete architecture_researcher
```

也可以启动一个本地私聊工作台：

```powershell
python -m orchestrator.pro_agent_workbench --port 8777
```

打开：

```text
http://127.0.0.1:8777/
```

工作台属于 `Muti-agent-Architecture` 控制层，只负责和长期 Pro 研究员对话、查看历史、运行宿主工具和并行下发研究任务。

工作台右侧可以直接查看：

- `文档/产物`：DeepSeek Pro 长文回复、工具说明、竞品研究报告、自我升级报告。
- `对话记录`：每个长期 Pro 的最近消息数量和跳转入口。

主对话区现在是直接沟通页：

- 顶部可以勾选本轮要调用的 DeepSeek Pro。
- 发出消息后，对话流会显示“本轮调用了哪些 DeepSeek Pro”。
- 每个 Pro 的回复会以独立消息卡显示。
- 产生 artifact 时，回复卡会显示对应 artifact id，可直接点开查看。
- 竞品闭环和自我升级闭环也会把报告追加到主对话流。
- 普通宿主工具调用、今日调研结果和 AI 技术突破文档也可以追加为消息卡片。

该数据库已被 `.gitignore` 忽略。

## 外部工具入口

```powershell
python -m orchestrator.pro_agent_cli tool github_repo_search `
  --args-json "{\"query\":\"multi agent character chat\", \"limit\": 5}"

python -m orchestrator.pro_agent_cli tool github_repo_fetch `
  --args-json "{\"repo\":\"agnaistic/agnai\"}"

python -m orchestrator.pro_agent_cli tool github_readme_fetch `
  --args-json "{\"repo\":\"agnaistic/agnai\", \"max_chars\": 6000}"

python -m orchestrator.pro_agent_cli tool hackernews_search `
  --args-json "{\"query\":\"LangGraph multi-agent workflow memory\", \"limit\": 5}"

python -m orchestrator.pro_agent_cli tool arxiv_search `
  --args-json "{\"query\":\"cat:cs.AI OR cat:cs.CL OR cat:cs.LG\", \"limit\": 10}"

python -m orchestrator.pro_agent_cli tool url_fetch `
  --args-json "{\"url\":\"https://github.com/agnaistic/agnai\", \"max_chars\": 6000}"
```

DeepSeek Pro 不会自己联网。它只提出工具调用请求；Codex/宿主执行工具，然后把观察结果回填给它。

## 并行研究入口

把四个默认研究任务同时派给四个 Pro：

```powershell
python -m orchestrator.pro_agent_cli parallel --default-briefs --max-workers 4
```

给指定 Pro 同时发送同一条消息：

```powershell
python -m orchestrator.pro_agent_cli parallel `
  --agents similar_project_scout ai_tech_scout `
  --message "请先提出需要调用的工具和参数，不要假装已经联网。"
```

## 自动竞品研究闭环

竞品 Pro 如果提出工具调用请求，可以直接运行完整闭环：

```powershell
python -m orchestrator.pro_agent_cli workflow competitor-scout --max-workers 8
```

这个流程会自动完成：

1. 执行 GitHub 搜索、官网抓取和 README 抓取。
2. 把真实工具返回回填给 `similar_project_scout`。
3. 生成候选项目名单和详细竞品报告。
4. 由 Codex 控制层生成“采用 / 部分采用 / 暂缓 / 弃用”的评估。
5. 把结果保存为 artifact，等待用户最终审批。

工作台右侧的“竞品闭环”按钮调用的是同一套控制层流程。

## 四角色工具审批闭环

当你希望“先给 Pro 提供所需工具，再让 Pro 返回报告，最后由 Codex 评估并交给你审批”时，直接运行四角色闭环：

```powershell
python -m orchestrator.pro_agent_cli workflow core-four --max-workers 8
```

也可以单独运行某个 Pro：

```powershell
python -m orchestrator.pro_agent_cli workflow young-ux-scout --max-workers 8
python -m orchestrator.pro_agent_cli workflow persona-scout --max-workers 8
python -m orchestrator.pro_agent_cli workflow ai-tech-scout --max-workers 8
```

这个流程会自动完成：

1. Codex/宿主按预置工具计划执行 GitHub、网页、Hacker News、arXiv 等工具。
2. 把真实工具返回交给对应 Pro，要求它只基于证据写详细报告。
3. Codex 控制层读取 Pro 报告，生成“采用 / 部分采用 / 暂缓 / 弃用”的详细评估。
4. 保存每个 Pro 的报告和 Codex 评估为 artifact。
5. 只有你审批后，Codex 才会把建议落到代码或产品方案里。

工作台右侧的“四角色审批闭环”按钮调用的是同一套控制层流程。

## 架构自我升级调研闭环

`architecture_self_upgrade_scout` 用来持续研究能提升当前控制层的脚本和功能：

```powershell
python -m orchestrator.pro_agent_cli workflow self-upgrade-scout --max-workers 8
```

这个流程会自动完成：

1. 搜索 GitHub 中的多 Agent 编排、MCP 工具层、长期记忆、任务队列和审批工作流项目。
2. 搜索 Hacker News 中的相关程序员社区讨论。
3. 抓取候选项目 README。
4. 把真实工具返回交给 `architecture_self_upgrade_scout` 生成升级报告。
5. Codex 控制层给出采用、部分采用、候选、暂缓、弃用评估。
6. 把完整报告保存为 artifact，等待用户审批后再由 Codex 实现。

这个闭环只生成研究报告和升级候选，不会让 DeepSeek Pro 自动改代码。

## AI 技术突破每日学习闭环

`ai_breakthrough_scout` 用来每天检索 AI 技术领域最新突破，并整理学习文档：

```powershell
python -m orchestrator.pro_agent_cli workflow ai-breakthrough-scout --max-workers 8
```

这个流程会自动完成：

1. 检索 arXiv 最新 AI/LLM/多模态/Agent 论文。
2. 检索 GitHub 高活跃 AI 工程项目。
3. 检索 Hacker News 等程序员社区讨论。
4. 把真实工具返回交给 `ai_breakthrough_scout` 生成中文详细解读。
5. Codex 生成学习价值评估，标注哪些值得精读、哪些只是趋势信号。
6. 把完整学习文档保存为 artifact，供你复习。

## 工具说明文档

让 DeepSeek Pro 生成维护文档：

```powershell
python -m orchestrator.pro_agent_cli manual
```

默认输出：

```text
docs/deepseek_pro_tool_manual.md
```
