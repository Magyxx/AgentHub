# V1.6.12 自升级候选项深度评估

本报告只对 V1.6.12 真实 `web_search` 产生的 5 个 backlog candidate 做深度评估。所有候选仍为 `candidate_only`，没有 proposal、没有 task_plan、没有实现、没有 release。

## Agent session audit 标准化

### 1. 具体用途

该候选用于统一控制层中 agent session、tool request、approval、artifact、codex evaluation、task envelope、checkpoint 和 executor result 的审计字段。现在这些证据已经分布在多个 runs 文件和 JSONL 中，但还缺少统一命名、统一生命周期和统一回放视角。它解决的问题不是“记录更多日志”，而是让用户可以回答：某个动作为什么发生、由什么来源触发、经过哪些审批、被哪个策略允许或阻断、是否产生文件变化、测试结果如何。

### 2. 为什么被选中

它与 AutoDevOps、Xians、FirstOps 的搜索结果相关。这些来源都强调 tool calls、model usage、activity logs、approval decisions、audit tracing 或跨运行时活动账本。它们没有证明具体实现可照搬，但共同支持一个方向：agent 控制层必须把行为过程作为一等审计对象，而不是只保存最终输出。

### 3. 背后原理

audit 事件标准化的工程原理是把异构动作转成统一事件模型。无论来源是 daily research、tool request、task dispatch、Skill review、checkpoint replay 还是 release snapshot，都应有 actor、source、decision、risk、permission、changed_files、test_result、parent/child relation 等字段。这样才能做回放、红队检查、演进总账和用户审核。它的价值在于降低追溯成本，并为未来工作台展示提供稳定数据，而不是先做 UI。

### 4. 当前架构适配程度

- 与控制层目标匹配度: 5/5
- 与现有模块兼容度: 5/5
- 实现复杂度: 4/5
- 风险可控度: 4/5
- 对 bytedance_comp 当前阶段的帮助: 4/5
- 对长期自升级能力的帮助: 5/5
- 证据强度: 3/5

fit_score: 30/35

fit_level: high

### 5. 适配到哪些模块

可能涉及：

- `orchestrator.task_intake`
- `orchestrator.task_dispatcher`
- `orchestrator.tool_observability`
- `orchestrator.checkpoint_replay`
- `orchestrator.artifact_review`
- `orchestrator.architecture_backlog`
- `orchestrator.evolution_ledger`
- `orchestrator.release_snapshot`

### 6. 优点

- 能让历史 runs 更容易回放。
- 能让用户知道每个候选和任务从哪里来。
- 能减少“任务为什么被阻断”的解释成本。
- 能为 workbench activity card 提供数据基础。
- 能在不改业务仓库的情况下提升控制层可信度。

### 7. 风险

- 可能需要兼容旧 runs 的字段缺失。
- 可能让 schema 变重。
- 如果一次性改所有模块，容易引入耦合。
- 如果字段过多，用户阅读成本会上升。
- 需要补充测试防止 implementation 没有 task_plan 等断链。

### 8. 最小安全落地方式

建议从 `docs_only` + `schema_only` 开始：先定义 audit event 字段表、事件类型、必填/可选字段和兼容旧记录规则。然后做 `report_only` 的 audit coverage 检查，不改执行逻辑。下一步可以 dry-run 生成标准化 audit view，但不替换现有 audit.jsonl。

### 9. 不应该做的版本

- 不做完整企业 dashboard。
- 不重写所有 runs 历史文件。
- 不改 executor 执行逻辑。
- 不把 audit 标准化变成自动审批。
- 不修改 bytedance_comp 或 road_to_boss。

### 10. 验收标准

- changed_files 只限控制层 docs/schema/tests。
- 新增或更新 audit schema。
- 能对至少 3 类历史 run 做 dry-run coverage report。
- 红队验证：缺 approval 的 task_plan 不得标为可执行。
- 测试覆盖 orphan implementation、artifact direct task_plan、missing audit fields。
- 不生成 proposal/task_plan，不调用 executor。

### 11. 推荐决策

accept_to_backlog

理由：它与当前控制层已有能力最贴近，能增强所有后续链路，且可以从文档和 schema 开始低风险落地。

## Project-level tool / MCP allowlist registry

### 1. 具体用途

该候选用于把工具权限从“全局工具是否可用”细化为“某个项目在某种上下文下能否请求某个工具”。例如 control_layer 可以申请 `web_search` 做自升级调研；bytedance_comp 在业务开发前可能只允许读取项目文档，不允许部署、上传或提交比赛作品；jiyuju 则要限制云函数、数据库和小程序文件修改。项目级 allowlist 能降低跨项目误用工具的风险。

### 2. 为什么被选中

它与 GovernsAI、Aberon、OperatorBoard 的来源相关。这些来源强调 tool/network scope、approval requirements、blocking、self-hosted governance 和 human-governed constraints。它们不能证明具体实现，但能支持一个判断：真实工具接入之后，单纯依赖全局 permission 不够，项目级边界会越来越重要。

### 3. 背后原理

allowlist 的工程原理是最小权限原则。工具不是“能用/不能用”的全局二元状态，而应该由 project_id、source_id、mode、risk_level、auth_status、approval_state、allowed_paths 共同决定。MCP 或外部工具尤其需要细分，因为同一个工具在 control_layer 中可能是低风险，在业务项目中可能变成高风险。

### 4. 当前架构适配程度

- 与控制层目标匹配度: 5/5
- 与现有模块兼容度: 4/5
- 实现复杂度: 3/5
- 风险可控度: 3/5
- 对 bytedance_comp 当前阶段的帮助: 4/5
- 对长期自升级能力的帮助: 5/5
- 证据强度: 3/5

fit_score: 27/35

fit_level: high

### 5. 适配到哪些模块

可能涉及：

- `orchestrator.permissions`
- `orchestrator.tool_source_registry`
- `orchestrator.connector_auth_health`
- `orchestrator.tool_request_inbox`
- `orchestrator.project_onboarding`
- `projects/<project_id>/permission_policy.json`
- `projects/<project_id>/project_profile.json`

### 6. 优点

- 减少不同项目之间权限混淆。
- 防止 public search、repo read、PR review 等工具源被误用。
- 与现有 GitHub tool source split 很契合。
- 能让用户审批时看到“这个工具为什么对这个项目可用或不可用”。
- 为 future MCP 接入提供边界。

### 7. 风险

- 涉及 permission，风险天然高。
- 如果策略表达过复杂，会增加维护成本。
- 可能与已有 project permission_policy 重叠。
- 错误配置可能造成过度阻断或误放行。
- 需要大量红队测试。

### 8. 最小安全落地方式

建议从 `docs_only` + `schema_only` 开始：先定义 project_tool_allowlist 的结构，不接真实工具执行。然后做 `dry_run` 策略评估，检查 control_layer、bytedance_comp、jiyuju 三个项目的工具可见性差异。所有真实执行仍由 tool request inbox 和 approve_once 控制。

### 9. 不应该做的版本

- 不接真实 MCP SDK。
- 不启用新工具。
- 不自动把 unknown auth 工具设为 healthy。
- 不绕过 tool request inbox。
- 不让 allowlist 自动生成 executable task_plan。

### 10. 验收标准

- changed_files 限 control layer docs/schema/tests。
- 测试覆盖 project A 允许、project B deny/ask。
- 红队覆盖 expired tool source、unknown auth、missing user approval。
- 不修改业务仓库。
- 不调用 executor。

### 11. 推荐决策

accept_to_backlog

理由：它是工具真实接入后的必要治理层，但必须以 schema/dry-run 起步，不能直接改执行逻辑。

## Agent activity workbench card

### 1. 具体用途

该候选用于在工作台展示 agent 活动、工具请求、审批状态、阻断原因、artifact、evidence level 和下一步动作。当前控制层已经生成大量 runs 产物，但用户需要进入不同目录阅读文件才能理解系统状态。activity card 的目标是降低查看成本，让“当前有哪些研究、哪些候选、哪些请求待审批、哪些被阻断”可以在一个视图里看到。

### 2. 为什么被选中

它与 OperatorBoard、Xians、Cordum 的来源相关。这些来源共同强调 activity logs、approvals、violation tracking、tool-risk controls 和 audit trails。它们没有证明 UI 形态应该如何做，但能支持“控制层活动需要可见化”的方向。

### 3. 背后原理

workbench activity 的工程原理是把底层事件转成用户可判断的信息卡片。用户并不需要每次打开 JSONL 才知道发生了什么，而应该看到 source、risk、decision_state、blocked_reason、next_action、requires_user_approval 等摘要。它不是执行系统，而是观察和审核入口。

### 4. 当前架构适配程度

- 与控制层目标匹配度: 4/5
- 与现有模块兼容度: 4/5
- 实现复杂度: 3/5
- 风险可控度: 4/5
- 对 bytedance_comp 当前阶段的帮助: 3/5
- 对长期自升级能力的帮助: 4/5
- 证据强度: 3/5

fit_score: 25/35

fit_level: medium

### 5. 适配到哪些模块

可能涉及：

- `orchestrator.artifact_review`
- `orchestrator.architecture_backlog`
- `orchestrator.tool_request_inbox`
- `orchestrator.evolution_ledger`
- `orchestrator.task_status`
- workbench

### 6. 优点

- 降低用户审核成本。
- 能把待审批请求集中展示。
- 能显示为什么某个动作被 deny/ask。
- 能增强用户对自动化状态的信任。
- 能帮助比赛开发前快速查看控制层状态。

### 7. 风险

- 容易把精力从核心治理转向 UI。
- 如果底层 audit 字段未标准化，卡片会不稳定。
- 可能出现状态显示和真实文件不一致。
- 需要前端/后端接口测试。
- 容易诱导“一键执行”功能，必须避免。

### 8. 最小安全落地方式

建议先 `report_only` 或 `review_only`：生成静态 `activity_card_preview.md`，不接实时 UI。等 audit schema 稳定后，再做只读 workbench 区域。卡片必须禁止一键执行、禁止一键生成 task_plan。

### 9. 不应该做的版本

- 不做完整企业 dashboard。
- 不做一键 approve / execute。
- 不把卡片变成业务产品页面。
- 不在 audit 标准化前接复杂 UI。
- 不修改业务项目。

### 10. 验收标准

- changed_files 不涉及业务仓库。
- 卡片只读。
- 无 execute_now / auto_apply。
- 测试覆盖 pending、blocked、deferred、approved_once consumed。
- 与 `artifact_review` 和 `tool_request_inbox` 状态一致。

### 11. 推荐决策

defer

理由：有价值，但应等待 audit 标准化和 project-level allowlist 更稳定后再做。

## Governance policy views

### 1. 具体用途

该候选用于把 approval、permission、tool scope、denied action、auth health、Skill review-only、business_execution_enabled 等策略状态整理成可审核视图。它解决的是用户理解成本问题：控制层规则越来越多，如果没有视图，用户很难判断某个工具为什么不能用、某个 Skill 为什么只能 review-only、某个 task 为什么被阻断。

### 2. 为什么被选中

它与 Intellios、GovernsAI、Aberon 的来源相关。这些来源强调 policy enforcement、approval workflow、tool/network scoping、audit 和 self-hosted governance。它们不能证明具体视图怎么做，但支持“治理策略需要可解释”的方向。

### 3. 背后原理

治理视图的工程原理是把散落的策略配置转换为用户能审核的决策表。permission_policy、tool_source_registry、connector_auth_health、skill_enablement_state、tool_request_queue 都是策略事实来源。视图不应改变策略，只应解释策略。这样可以避免隐藏规则导致用户误以为系统失控。

### 4. 当前架构适配程度

- 与控制层目标匹配度: 4/5
- 与现有模块兼容度: 4/5
- 实现复杂度: 3/5
- 风险可控度: 4/5
- 对 bytedance_comp 当前阶段的帮助: 2/5
- 对长期自升级能力的帮助: 4/5
- 证据强度: 3/5

fit_score: 24/35

fit_level: medium

### 5. 适配到哪些模块

可能涉及：

- `orchestrator.permissions`
- `orchestrator.skill_governance`
- `orchestrator.tool_source_registry`
- `orchestrator.connector_auth_health`
- `orchestrator.tool_request_inbox`
- `orchestrator.evolution_ledger`
- workbench

### 6. 优点

- 降低策略理解成本。
- 能帮助用户发现过宽权限。
- 能解释 Skill 为什么不能 execute。
- 能辅助 real_tool_request 审批。
- 能减少“我明明连接了 GitHub，为什么不能用”的混淆。

### 7. 风险

- 可能与 runbook、ledger、status 文档重复。
- 如果视图太多，会产生治理噪音。
- 策略解释错误可能比没有视图更危险。
- UI 化后需要持续同步真实状态。
- 对当前比赛内容推进帮助有限。

### 8. 最小安全落地方式

建议 `docs_only` 或 `report_only`：先生成 `governance_policy_snapshot.md`，只读汇总当前 permission、Skill、tool source、auth health 状态。不做实时 UI，不做自动决策。

### 9. 不应该做的版本

- 不做多租户权限平台。
- 不做复杂合规控制台。
- 不加入自动 approve。
- 不把视图结果作为执行依据。
- 不替代用户审批。

### 10. 验收标准

- 视图只读。
- 能标出 deny/ask/allow 来源。
- 能说明 stale/unknown/expired auth。
- 红队验证视图不能执行工具。
- 测试覆盖 Skill execute deny、public search expired、repo read unknown。

### 11. 推荐决策

defer

理由：方向有价值，但当前已有多个治理文档和 ledger，短期优先级低于 audit 和 evidence gate。

## Daily research source evidence quality gate

### 1. 具体用途

该候选用于在 daily research 结果进入 research artifact 和 backlog candidate 之前，强制检查来源类型、freshness、confidence、supported claims、unsupported claims、requires_human_review 和 evidence_level。它解决的是“真实联网结果看起来很有用，但其实证据不足”的问题。V1.6.12 正好说明了这一点：10 个来源都相关，但大多仍是产品页面，不能直接当作实现依据。

### 2. 为什么被选中

它与 Cordum、OCCP、AgentOven 的来源相关，也与本轮所有 source_evidence 的质量判断相关。Cordum 支持控制面治理方向，OCCP 支持 gate-based 语言，AgentOven 支持 registry/observability 分组。它们共同说明，自升级研究需要证据闸门，而不是靠模型总结直接进入 backlog。

### 3. 背后原理

source evidence gate 的工程原理是把“信息获取”和“结论采纳”拆开。搜索结果只能产生 facts 和 source evidence；Codex evaluation 才能形成 inferences；用户审核后才可能进入 backlog。闸门负责阻断低证据、高风险、无来源或把推断写成事实的内容，避免 daily research 污染控制层演进。

### 4. 当前架构适配程度

- 与控制层目标匹配度: 5/5
- 与现有模块兼容度: 5/5
- 实现复杂度: 4/5
- 风险可控度: 5/5
- 对 bytedance_comp 当前阶段的帮助: 4/5
- 对长期自升级能力的帮助: 5/5
- 证据强度: 4/5

fit_score: 32/35

fit_level: high

### 5. 适配到哪些模块

可能涉及：

- `orchestrator.daily_research`
- `orchestrator.source_deduper`
- `orchestrator.tool_result_cache`
- `orchestrator.tool_observability`
- `orchestrator.artifact_review`
- `orchestrator.architecture_backlog`
- `schemas/source_evidence.schema.json`

### 6. 优点

- 防止 dry_run 和 real_tool 混淆。
- 防止社区热度被当作 high evidence。
- 强制列出 unsupported claims。
- 提高 backlog candidate 质量。
- 能保护长期 Pro 不把推断写成事实。

### 7. 风险

- 可能增加 daily research 产物复杂度。
- 过严可能让一些有价值线索无法进入候选。
- 需要处理旧 artifact 缺字段情况。
- 需要明确定义 official_doc、repo、paper、community、blog 的评分。
- 需要测试防止 fake high evidence。

### 8. 最小安全落地方式

建议从 `schema_only` + `dry_run` 开始：先定义 gate validation 报告，不阻断现有流程。然后让 daily_research 在生成 artifact 前输出 `source_evidence_quality_report.md/json`。只有明显违规，例如无 source_ref、dry_run 标 high evidence、失败工具无 failure_reason，才标记 blocked。

### 9. 不应该做的版本

- 不直接拒绝所有 medium evidence。
- 不把 gate 变成自动实现建议。
- 不自动进入 proposal。
- 不要求每条线索都有论文级证据。
- 不修改业务项目。

### 10. 验收标准

- changed_files 限控制层 docs/schema/tests。
- 测试覆盖 dry_run 标 high evidence -> fail。
- 测试覆盖 missing source_ref -> fail。
- 测试覆盖 community only high evidence -> fail。
- 测试覆盖 failed tool call missing failure_reason -> fail。
- 不生成 task_plan，不调用 executor。

### 11. 推荐决策

accept_to_backlog

理由：它直接增强真实联网自升级闭环，是 RC-5 候选能否安全成立的关键。
