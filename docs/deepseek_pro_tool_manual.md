# 长期 Pro Agent 工具执行与维护文档

本文档解释 DeepSeek Pro 环境中，长期运行的 Pro Agent 如何与外部工具交互，工具执行链路，会话记忆管理，以及密钥、额度、引用、版权风险的治理机制。适用于 `Muti-agent-Architecture` 的运维和二次开发。

## 1. 架构概览

系统采用“Agent 提出请求 — 宿主（Codex）执行 — 结果返回”的分离模式。DeepSeek Pro 本身**不具备自主浏览网页的能力**（`deepseek_does_not_browse_by_itself: true`），所有需要访问外部资源的操作均通过宿主端的工具桥接完成。这一设计既保证了模型安全，也允许精确控制网络访问、费用和版权边界。

关键角色：
- **Pro Agent**：专注于研究任务的长期智能体，拥有 `mission`、种子记忆和默认工具提示。
- **Codex（宿主）**：负责实际调用工具、评估 Agent 提交的研究成果，并决定是否落地到代码库；承担密钥保管、额度控制和版权审查的责任。
- **工具**：一组预定义的宿主侧功能模块，例如 `github_repo_search`、`url_fetch` 和 `codex_evaluation_handoff`。

## 2. Pro Agent 如何请求外部工具

### 2.1 工具暴露形式

工具通过 Agent 配置中的 `default_tool_hints` 声明可用工具列表。例如，`similar_project_scout` 的提示为：

```
"default_tool_hints": [
  "github_repo_search",
  "url_fetch",
  "codex_evaluation_handoff"
]
```

这些 `hints` 会在对话初始化时写入 Agent 的工作记忆，让 Pro Agent 知道当前可调用的工具名称及简要用途。在对话过程中，Agent 通过**对话消息中的结构化指令**请求工具执行，格式如下：

```
🛠️ TOOL_REQUEST
{
  "tool": "github_repo_search",
  "params": {
    "query": "multi-agent chat open source",
    "limit": 5
  }
}
```

该请求不会直接递送到外部 API，而是由 Codex 拦截并解释。

### 2.2 请求流转

1. Pro Agent 根据研究需求生成 TOOL_REQUEST 块，附在对话回复的尾部。
2. Codex 从对话流中解析出 `TOOL_REQUEST`，校验参数是否在工具的合法范围。
3. 校验通过后，Codex 调用相应的工具执行器。
4. 执行器返回的结果（文本摘要、结构化数据等）被包装成系统消息回注到 Agent 的会话上下文中。
5. Pro Agent 根据新信息继续推理，或请求更多工具。

该闭环保证 Agent 的逻辑始终在安全沙箱内运行，而 I/O 操作由宿主严格控制。

## 3. Codex（宿主）如何执行工具

### 3.1 工具定义规范

每条工具的定义包含：
- `purpose`：功能描述
- `inputs`：参数名称与含义（如 `query`、`limit`、`url`、`max_chars`）
- `output`：返回结构说明
- `limits`：执行约束（仅限公开仓库、无登录态、跳过二进制内容等）

示例 —— `url_fetch` 工具：

```json
{
  "name": "url_fetch",
  "purpose": "Fetch a public HTTP/HTTPS page excerpt for later summarization.",
  "inputs": {
    "url": "Public URL",
    "max_chars": "Character budget"
  },
  "output": "Text excerpt, content type, and source URL.",
  "limits": [
    "No login/cookie support.",
    "Skips binary content.",
    "Respect copyright limits."
  ]
}
```

### 3.2 执行流程

1. **解析请求**：从 TOOL_REQUEST 提取 `tool` 名称和 `params`。
2. **参数验证**：依据工具定义的输入模式，确保必填字段存在，数值在允许范围（例如 `limit` 必须在 1-10）。若参数非法，返回结构化错误，不执行外部调用。
3. **额度检查**：查询该工具的当日调用次数/字符消耗配额（详见第 5 节）。额度耗尽时，拒绝执行并返回 “quota exceeded”。
4. **安全调用**：
   - `url_fetch` 仅发起 GET 请求，遵循 `limits` 中的约束，不携带任何认证信息，自动截断到 `max_chars`。
   - `github_repo_search` 使用公共 API 端点，遵守速率限制，仅抓取公开仓库元数据。
   - 所有网络请求通过宿主侧的统一出口，保证来源 IP 可控，并可记录审计日志。
5. **结果清洗**：返回的文本会进行版权敏感性过滤（见第 6 节），去除明显的版权声明块、完整版权作品片段等，只保留摘要级信息。
6. **回注会话**：清洗后的结果封装为系统消息，格式为：

   ```
   🧾 TOOL_RESULT
   {
     "tool": "url_fetch",
     "status": "ok",
     "data": { ... }
   }
   ```

   注入到当前 Agent 会话记忆的末尾，这样 Pro Agent 在下一轮思考时即可感知新知识。

### 3.3 `codex_evaluation_handoff` 特殊处理

该工具是 Agent 将研究成果**交付给 Codex 评估**的专用管道。Pro Agent 调用时，会产出包含 `agent_id` 和建议摘要的 handoff 对象。Codex 收到后：

- 不直接修改源码。
- 将 handoff 放入评估队列，由 Codex 内部的 “评审模块” 进行审查。
- 评审结果以系统消息形式返回给 Agent，允许迭代改进。

规则 `codex_evaluates_before_implementation: true` 确保任何代理的输出不会在未经人工/高级逻辑审核的情况下进入生产环境。

## 4. 会话记忆保存机制

### 4.1 记忆结构

每个 Pro Agent 的会话记忆由三个部分组成：

- **种子记忆（`seed_memory`）**：在 Agent 定义中固化下来的初始领域知识，Agent 启动时注入，不可自动修改。
- **对话历史**：Agent 与 Codex 之间的完整消息记录，包括 TOOL_REQUEST、TOOL_RESULT 以及普通对话文本。
- **上下文摘要**：当对话长度超出模型上下文窗口时，Codex 会触发“记忆压缩”，将较早的对话块转化为摘要，保留关键发现与引用来源。

### 4.2 长期存储

- 所有 Agent 的记忆持久化在宿主端的**会话存储服务**中，按 `agent_id` 和 `session_id` 索引。
- 每次工具执行、Handoff 评审、用户输入后，记忆都会自动附加新消息并落盘（通常采用追加日志 + 检查点机制）。
- 定期触发摘要生成，将超过 N 条（可配置）的历史记录聚合为浓缩文本，附上原始引用链接（如果来自 `url_fetch`）。
- 如果系统重启，Agent 将从最近一次保存的会话状态恢复，包含种子记忆、历史摘要和最近几轮完整对话，保证任务不中断。

### 4.3 引用与溯源

为保证研究可追溯，任何来自外部工具的信息，在记忆中都保持**源头引用**：
- `url_fetch` 的结果会附带 `source_url`；
- `github_repo_search` 的结果会保留 `url` 和仓库全名。

当记忆被压缩成摘要时，保留关键引用，以满足后续的版权审核和评估。

## 5. 密钥与额度控制

所有秘密（包括 API Key、Token）**绝不**进入 Prompt（`secrets_never_enter_prompt: true`）。密钥管理完全在宿主端：

- **存储**：密钥使用宿主环境的密钥管理服务（如环境变量、Vault）存储，启动时注入工具执行器，不暴露给 Agent。
- **传输**：工具执行器直接使用密钥调用外部 API；请求日志中不会记录完整密钥。
- **额度控制**：
  - 每种工具独立计费/计数，例如 `url_fetch` 有每日字符总量限制、每月调用次数上限；`github_repo_search` 有每分钟和每日限制。
  - 额度计数器由宿主维护，在工具执行前检查；当剩余额度低于阈值时，工具返回友好错误，Codex 可向 Agent 建议降级策略（如使用缓存结果）。
  - 可以在运维后台实时调整额度，无需重启服务。
- **速率限制**：宿主除了遵守外部 API 的 rate limit，还对每个 Agent 单分钟内的工具请求数做限制，防止异常循环导致的滥用。

## 6. 引用与版权风险控制

由于 Pro Agent 会大量使用 `url_fetch` 获取外部网页内容，必须防范版权侵权风险。策略如下：

### 6.1 内容抓取限制
- `url_fetch` 仅获取页面的文本片段（`max_chars` 预设为 1500-3000 字符），该数量仅用于分析和摘要，不构成对原作品的实质性复制。
- 工具明确声明 `Skip binary content`，不抓取图片、音视频等媒体。
- 不访问付费墙、登录墙后的内容（`No login/cookie support`）。

### 6.2 自动版权过滤
- 在 `url_fetch` 返回结果前，宿主会应用一组模式匹配规则，移除明确标注“版权所有”、“All Rights Reserved”的新闻全文或长段落；仅保留标题、元信息和简短摘要。
- 对于 GitHub 搜索结果，仅返回仓库元数据（名称、星数、描述、更新时间），不复制代码文件内容。

### 6.3 加工与评价原则
- Pro Agent 的任务是**提炼可学习做法**、**研究信息架构与风格**、**寻找公共领域素材原型**，并非直接复制内容。
- 种子记忆中的人物原型（孙悟空、福尔摩斯等）已标记为“区分公共领域、历史人物、现代版权角色和真人风险”，Agent 在研究中会主动识别并建议如何避免版权冲突。
- 最终产出必须经过 Codex 的 `codex_evaluation_handoff` 过程，Codex 会额外检查引用源是否合规；若有风险，退回 Agent 重新修订。

### 6.4 审核日志
- 所有 `url_fetch` 和 `github_repo_search` 的调用记录（URL、参数、时间、返回字节数）都计入不可篡改的审计日志，供事后审查。
- Handoff 评估日志保留完整的建议原文与最终采纳版本，便于追溯决策链。

## 7. 自动工具审批闭环

当用户要求“先提供工具，再由 Pro 返回详细报告，最后交给 Codex 评估并等待审批”时，优先使用自动闭环，而不是让 Pro 在聊天里反复声明缺少工具。

### 7.1 四角色总闭环

```powershell
python -m orchestrator.pro_agent_cli workflow core-four --max-workers 8
```

该命令会并行运行：

- `similar_project_scout`：竞品/相似项目侦察。
- `young_ux_scout`：年轻化页面和交互趋势研究。
- `persona_scout`：可学习人设资料与版权边界研究。
- `ai_tech_scout`：AI 圈新功能、新架构和可落地提升研究。

每个 Pro 的输入必须来自宿主工具的真实返回；报告必须列出证据、建议、数据缺口和交给 Codex 的评估请求。Codex 随后生成采用、部分采用、暂缓、弃用和审批项，用户做最终决定。

### 7.2 单角色闭环

```powershell
python -m orchestrator.pro_agent_cli workflow young-ux-scout --max-workers 8
python -m orchestrator.pro_agent_cli workflow persona-scout --max-workers 8
python -m orchestrator.pro_agent_cli workflow ai-tech-scout --max-workers 8
python -m orchestrator.pro_agent_cli workflow competitor-scout --max-workers 8
```

单角色闭环适合用户想单独追问某个 Pro、追加资料或先验收某一类研究。所有产物会保存为 artifact，并进入对应 Pro 的长期对话记录。

## 8. 运维与故障处理

- **工具不可用**：若外部 API 宕机，宿主返回 `status: "error"`，包含错误码，Agent 会收到系统消息，告知稍后重试或采用替代数据源。
- **额度耗尽**：宿主在月度配额用尽时，可配置为自动发送警报，并回复 Agent 冻结通知，避免产生超额费用。
- **记忆损坏**：定期快照备份会话存储，支持恢复到上一个检查点。
- **Agent 行为异常**：若 Agent 请求超限、陷入循环，宿主可强制注入暂停指令或重置会话记忆，保留种子记忆重新开始。

## 9. 总结

本架构通过分离 Agent 的认知能力与宿主工具的执行权限，实现以下几点安全治理：
- **DeepSeek Pro 不自生浏览**，所有外部访问通过受控工具。
- **密钥永不在 Prompt 中出现**，额度计数在宿主层实时生效。
- **工具结果自动裁剪和过滤**，保护版权并遵守合理使用原则。
- **研究输出必须经 Codex 评估才能落地**，将人的判断引入循环。

以上机制为长期运行的多 Pro Agent 系统提供了稳定、合规、可追溯的基础。维护人员可根据实际需要对工具定义、额度、记忆压缩策略进行调整，但应始终遵循 `rules` 中列出的核心约束。
