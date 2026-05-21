# V1.6.12 用户学习指南

## 1. 本轮 10 个来源大致分成哪几类

本轮来源可以粗略分成四类。

第一类是 agent control plane 产品定位类，例如 Cordum、AgentOven、FirstOps。它们把 AI agent 的治理问题抽象成控制面：agent 可以调用工具、运行工作流、使用模型，但这些动作不能散落在黑箱里，必须有 registry、approval、audit、observability。

第二类是 self-hosted / enterprise governance 类，例如 Aberon、GovernsAI、Intellios。它们强调权限、审批、成本、合规、工具范围和用户可控边界。这类来源对你的本地控制层尤其有启发，因为你的目标不是把所有能力交给外部平台，而是让本地宿主掌握工具执行和审批权。

第三类是 human-governed operation 类，例如 OperatorBoard、Xians。它们强调人类审批、活动日志、队列、违规追踪和可回放。它们适合帮助理解为什么 task acquisition、claim、retry、checkpoint、audit 不是“多余流程”，而是自动化可控的基础。

第四类是 gate / verified autonomy 类，例如 OCCP。它们提醒我们：自动化从建议到执行应该经过多个闸门，而不是一次性放开。

## 2. Agent control plane 是什么

Agent control plane 可以理解为“管理 agent 行动的控制层”。模型负责生成内容，agent 负责把目标拆成行动，control plane 负责决定这些行动能不能发生、如何记录、什么时候需要人类介入。

在你的架构里，control plane 不是某个单独 UI，而是一组机制：project onboarding、permission policy、tool registry、Skill governance、daily research、artifact review、architecture backlog、task intake、dispatcher、checkpoint、audit、evolution ledger。它们共同回答一个问题：自动化可以帮忙，但不能失控。

## 3. Agent workflow governance 是什么

Agent workflow governance 是对 agent 工作流的治理。它关心的不是“agent 能不能完成任务”，而是“agent 完成任务的过程是否可控”。例如：

- 任务从哪里来？
- 是否经过用户批准？
- 是否可以调用工具？
- 是否越过 allowed_files？
- 是否读取 secret？
- 是否有 checkpoint？
- 失败后是否能 retry？
- 结果是否进入 artifact/backlog/proposal？

你现在的 RC-3 和 RC-4 就是在补这个层面：任务获取、队列、claim、retry、audit，以及真实工具接入前置层。

## 4. 为什么 audit / permission / allowlist / checkpoint / observability 是核心

audit 让你事后能追溯发生了什么。permission 让你事前阻断不该发生的事情。allowlist 让不同项目只能使用它们被允许的工具和路径。checkpoint 让执行过程有中间证据，不是一口气改到底。observability 让你知道工具调用是否成功、是否被阻断、耗时多少、成本多少、是否复用了缓存。

这五个能力组合起来，才使自动化真正可控。否则 daily research 可能把低质量结果写成结论，Skill 可能越权执行，工具可能绕过审批，业务仓库可能被误改。

## 5. 为什么不能看到一个项目就照搬

本轮来源大多是产品官网或公开说明。它们能说明某个方向在行业里常见，但不能证明它的代码质量、架构细节、维护状态、适配成本或生产可靠性。

更重要的是，你的系统是本地多智能体控制层，不是企业 SaaS，不是多租户合规平台，也不是商业 agent runtime。照搬会带来过度工程：重框架、复杂 UI、权限平台、服务端 runtime、身份系统、部署系统。现在这些都不是瓶颈。

所以正确做法是提炼原则，而不是复制产品。

## 6. 为什么候选进入 backlog 不等于已经采用

候选进入 backlog 只表示“值得以后评估”。它还没有 proposal，没有用户审批，没有 task_plan，没有 allowed_files，没有测试计划，也没有执行结果。

当前链路应该始终是：

```text
artifact -> codex_evaluation -> backlog_candidate -> user_review -> backlog_proposal -> user_approval -> draft_task_plan -> executable_task_plan -> implementation -> tests -> release
```

任何一步都不能跳过。

## 7. 当前架构已经具备哪些相似能力

当前控制层已经具备：

- Project onboarding shadow gate
- permission_policy
- Skill review-only governance
- architecture_backlog
- artifact_review
- daily_research dry_run / real_tool_request / real_tool gate
- tool source registry
- connector auth health
- tool result cache
- source evidence
- tool observability
- task acquisition / queue / claim / retry / audit
- checkpoint replay
- evolution ledger
- release snapshot

这些能力说明你的架构已经不是简单脚本，而是在形成一个本地 agent control plane。

## 8. 当前架构还缺哪些能力

当前最值得补的是：

- agent session audit 标准化
- project-level tool / MCP allowlist
- daily research source evidence quality gate
- 更清晰的用户审核材料
- 更稳定的工作台只读可见性

暂时不急的是：

- 企业 dashboard
- 多租户权限
- 完整 identity layer
- Temporal / Redis / Postgres
- OpenHands / Claude Code executor / OpenCode executor
- 自动业务执行放开

## 9. 如果要继续学习，下一轮应该查什么

下一轮不应该泛搜“agent control plane”，而应该更聚焦：

- agent audit event schema
- AI tool permission policy design
- MCP server allowlist best practices
- human-in-the-loop approval workflows for coding agents
- evidence quality scoring for web research agents
- task provenance and adoption ledger

更理想的证据来源包括：

- 开源仓库源码
- 设计文档
- issue / discussion
- 官方技术文档
- 论文或工程博客
- 失败案例和限制说明

这样才能从“方向正确”走向“实现可落地”。
