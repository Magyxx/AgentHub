# 六个长期 Pro 闭环评估报告 - 2026-05-15

本轮目标：并行运行六个长期 DeepSeek Pro 的一轮工具闭环，让每个 Pro 基于宿主真实工具返回生成报告，再由 Codex 给出采用、部分采用、暂缓、弃用和审批项。

## 运行结果

| Pro | 状态 | Artifact | Codex 结论 |
|---|---|---|---|
| 竞品侦察 Pro | 完成 | `similar_project_scout-1778823391890` | 采用 BotGroup.Chat 与 Agnai 的架构/交互模式；不复制源码和视觉。 |
| 年轻化体验 Pro | 完成 | `young_ux_scout-1778823356386` | 部分采用：先做低成本入口、状态反馈和空状态；暂缓复杂动效和内容流。 |
| 人设雷达 Pro | 完成 | `persona_scout-1778823335695` | 部分采用：公共领域和古典原型优先；真人只做受启发的虚构角色。 |
| AI 技术哨兵 Pro | 完成 | `ai_tech_scout-1778823353508` | 采用工具审计与 artifact-first；MCP/LangGraph 进入后续路线图。 |
| 架构自我升级 Pro | 完成 | `architecture_self_upgrade_scout-1778823375999` | 采用 artifact/对话可见性、审批点、工具白名单；暂缓重框架替换。 |
| AI 突破解读 Pro | 完成 | `ai_breakthrough_scout-1778823399573` | 只作为趋势学习：浏览器 Agent、非 embedding 记忆、科学文献接入难题。 |

四个核心 Pro 总报告：`ai_tech_scout-1778823391901`。

## 分角色评估

### 1. 竞品侦察 Pro

**主要证据**

- `maojindao55/botgroup.chat`：1647 stars，2026-05-14 更新，AI 群聊调度器、角色配置、流式对话，相关度最高。
- `agnaistic/agnai`：732 stars，2026-05-14 更新，成熟角色聊天、Provider 适配、Guest 模式、角色卡/记忆体系。
- `botgroup.chat-server`：52 stars，可学习 Docker/Go 后端/认证/Redis 部署层，但成熟度较低。

**Codex 采用**

- 采用 BotGroup.Chat 的群聊入口、调度器、角色/群组配置思路。
- 采用 Agnai 的角色卡、Provider 适配、Guest 模式、长期记忆/世界书思路。
- README 抓取和报告生成流程可扩展为其他 Pro 的通用研究能力。

**Codex 弃用/暂缓**

- 弃用直接复制竞品源码或视觉。
- 弃用直接复用 AGPL 项目源码。
- 后置单平台机器人、低星实验项目和平台强耦合实现。

### 2. 年轻化体验 Pro

**主要证据**

- Discord clone / React UI 项目提供了实时消息、成员管理、频道/服务器创建、暗色模式、附件上传等实践证据。
- 权威文章抓取失败：Smashing Magazine 和 NNGroup 相关 URL 返回 404。
- 部分 GitHub 搜索遇到 403 或低相关项目。

**Codex 采用**

- 一级角色/群聊入口：降低上手成本。
- 状态反馈：在线、生成中、未读、工具执行中。
- 空状态和骨架屏：低成本改善首次体验。
- 核心动作两步内完成，作为 UI 验收指标。

**Codex 部分采用/暂缓**

- 角色切换中枢先做标签/列表，不做复杂环形转盘。
- 微交互只做发送、加载、成功反馈，不做粒子或重动效。
- 暂缓重玻璃拟态、霓虹主题和复杂瀑布流。

### 3. 人设雷达 Pro

**主要证据**

- Project Gutenberg 可访问，确认是公共领域文本入口。
- Cornell 公共领域指南页面可访问，但抓取内容被样式噪声淹没，关键表格未提取。
- 美国版权局 PDF 返回 403。
- GitHub 未找到可直接使用的公共领域角色数据集。

**Codex 采用**

- 公共领域/古典文学原型。
- 受启发的虚构角色，而非直接模仿真人或现代 IP。
- 侦探型、哲学诘问型、古典军师型、讽刺评论型等通用人格方向。

**Codex 限制/弃用**

- 鲁迅风格只可做虚构评论员，不使用姓名、肖像、生平或可识别真人身份。
- 福尔摩斯只基于公版与通用推理风格，不模仿现代影视改编。
- 爱丽丝、疯帽子、德古拉等避免现代影视视觉元素。
- 弃用真实人物姓名/肖像商业角色、现代 IP 复刻、不明授权角色数据集。

### 4. AI 技术哨兵 Pro

**主要证据**

- `modelcontextprotocol/servers`：MCP 参考实现与工具生态信号很强。
- `langchain-ai/langgraph`：32080 stars，MIT，主打持久执行、人机协同和短/长期记忆。
- `crewAIInc/crewAI`：51426 stars，MIT，可参考 Crews/Flows 和工具生态。
- `microsoft/autogen`：58034 stars，但已进入维护模式，官方建议新用户转向 Microsoft Agent Framework。
- arXiv 请求 429，学术证据缺失。

**Codex 采用**

- 工具调用审计表：记录参数、来源、时间和截断策略。
- artifact-first：所有 Pro 工作流必须保存可追踪产物。
- MCP/tool registry 思路：先学习协议边界，当前仍保留本地工具注册表。

**Codex 暂缓/弃用**

- LangGraph checkpoint 放入后续生产化路线，不立即替换轻量 runner。
- AutoGen/CrewAI 只参考模式，不直接引入重框架。
- 暂缓 deep research 自动循环，直到预算、停止条件和引用审计完善。
- 弃用外部 Agent 自动改代码、未审计远端脚本、把社区热度当作验证结论。

### 5. 架构自我升级 Pro

**主要证据**

- LangGraph：持久执行、人机协同、记忆、可观测性。
- CrewAI：多 Agent 协作和控制面追踪。
- mcp-agent：MCP 与 Temporal 持久化执行模式。
- AutoGen：维护模式，但 MCP 和 AgentTool 思路可参考。
- GitHub 搜索中部分任务队列/审批流查询遇到 403 限流。

**Codex 采用/候选**

- artifact 与对话可见性：已有表结构，应补稳定工作台能力。
- 审批点：工具执行前、代码生成后、实现落地前都可设置 waiting_for_approval。
- 工具白名单与安全边界：维持 DeepSeek 提议、宿主执行、Codex 评估、用户审批三段式。
- LangGraph、mcp-agent、CrewAI 进入升级候选池，只吸收模式，不整体迁移。

**Codex 弃用**

- 让 DeepSeek Pro 自动修改本仓库代码。
- 一次性引入多个大型 Agent 框架。
- 未审计外部脚本自动执行。

### 6. AI 突破解读 Pro

**主要证据**

- arXiv 两次失败：429 和读取超时。
- GitHub 搜索因 403 限流失败。
- Hacker News 返回可用社区信号：
  - `agent-browser-protocol`：155 points，浏览器 Agent 协议。
  - `memU`：7 points，无 embedding 多模态记忆框架。
  - Valyu DeepSearch V2 博客：科学文献接入 LLM/Agent 的工程困难。

**Codex 学习价值**

- 优先学习浏览器 Agent 协议，但只看架构和讨论分歧。
- memU 只作为记忆方案观察对象，不能直接采纳。
- 科学文献接入难题可转给架构 Pro 作为 RAG/文档处理专项。

**Codex 暂缓**

- 今日缺少论文和仓库活跃度证据，不把任何项目当作“已验证突破”。
- 不进入实现计划，只进入学习和观察池。

## 总审批单

建议你逐项决定：

1. 是否批准把 BotGroup.Chat 和 Agnai 的角色配置、调度器、Provider 适配、Guest 模式纳入产品架构参考。
2. 是否批准 UI 第一版只做低成本入口、状态反馈、空状态、骨架屏和两步内核心动作。
3. 是否确认复杂动效、环形角色转盘、重玻璃拟态、瀑布流暂缓。
4. 是否批准第一批角色模板只使用公共领域/古典原型。
5. 是否确认真实人物只做受风格启发的虚构角色，不使用姓名、肖像和可识别身份。
6. 是否批准实现工具调用审计表。
7. 是否批准 artifact-first 作为所有 Pro 工作流的强制输出。
8. 是否批准先补 artifact/对话可见性与审批点，再讨论 LangGraph checkpoint、MCP 适配和任务队列。
9. 是否确认 AI 突破 Pro 本轮只作为学习资料，不进入实现。

## 审批状态

用户已在 2026-05-15 明确确认：总审批表全部通过。

因此后续实现可以按以下原则推进：

- 批准采用 BotGroup.Chat 与 Agnai 的架构参考，但不复制源码或视觉。
- 批准 UI 第一版采用低成本入口、状态反馈、空状态、骨架屏和两步内核心动作。
- 批准复杂动效、环形角色转盘、重玻璃拟态和瀑布流暂缓。
- 批准第一批角色模板只使用公共领域/古典原型。
- 批准真实人物只做受风格启发的虚构角色，不使用姓名、肖像和可识别身份。
- 批准实现工具调用审计表。
- 批准 artifact-first 作为所有 Pro 工作流的强制输出。
- 批准先补 artifact/对话可见性与审批点，再讨论 LangGraph checkpoint、MCP 适配和任务队列。
- 批准 AI 突破 Pro 本轮只作为学习资料，不进入实现。

## 稳定版本上传计划

用户要求：在一个较稳定版本中做一次 GitHub 上传，便于回退和试错。

当前检查结果：

- `D:\code\Muti-agent-Architecture` 不是 Git 仓库，没有 `.git/config`。
- 当前 PowerShell 环境未发现 `git` 命令。
- GitHub 连接器已登录账号 `Magyxx`，但未返回已安装/可访问仓库。
- 已先生成本地源码快照：`runs/stable_snapshots/muti-agent-architecture-stable-20260515-134850.zip`。该快照只包含源码、文档、测试和配置模板，不包含 `.env.local`。

因此 GitHub 上传需要先完成其一：

1. 用户提供一个已存在并授权给 Codex/GitHub App 的目标仓库，例如 `Magyxx/muti-agent-architecture`。
2. 或在本机安装并登录 `git`/`gh`，再由 Codex 初始化本地仓库、提交并推送。
3. 或用户先在 GitHub 创建空仓库并安装 Codex GitHub App，然后 Codex 用 GitHub API 创建稳定快照分支。

## 数据缺口

- GitHub 多次触发 403 rate limit，影响部分搜索完整性。
- arXiv 出现 429 和读取超时，本轮 AI 前沿论文证据不足。
- 美国版权局 PDF 返回 403；Cornell 页面抓取到页面壳但未提取关键表格。
- 年轻化 UX 缺少权威用户行为文章和主流 App 设计系统分析。

## Codex 总建议

第一优先级不应是引入重框架，而是把现有控制层闭环做扎实：

1. 工具调用审计。
2. artifact-first 强制产出。
3. 对话和产物可见性。
4. 用户审批点。
5. 角色/群组配置和调度器产品化。

这些改动与六个 Pro 的共同建议一致，风险低，也最能立刻提升当前系统的可靠性和可展示性。
