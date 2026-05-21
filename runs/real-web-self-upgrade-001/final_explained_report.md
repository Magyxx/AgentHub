# V1.6.12 最终解释报告

## 1. 本轮自升级调研结论

本轮真实 `web_search` 返回 10 条与 AI Agent 控制面、工作流治理、审批、审计、工具权限、registry、observability 相关的公开来源。整体结论是：当前本地多智能体控制层的演进方向是合理的，尤其是 permission、approval、audit、tool request、evidence quality、activity visibility 这些能力，与外部控制面实践高度同频。

但这些来源主要是公开产品页面或官方介绍，不能证明具体实现质量，也不能作为直接实现依据。因此 Codex evaluation 给出的是 `partially_accept`，而不是直接 accept。

## 2. 当前控制层值得学习的方向

最值得学习的是三类能力：

1. 审计与活动账本：把 agent session、tool request、approval、artifact、candidate、task envelope、checkpoint 统一到可追溯结构。
2. 项目级工具边界：不同项目拥有不同 tool / MCP allowlist、deny/ask 策略和 auth health 状态，避免跨项目误用工具。
3. 证据质量闸门：daily research 进入 artifact 和 backlog 前，强制标记 source type、freshness、confidence、unsupported claims 和 human review。

这些方向能增强控制层本身，不会直接推进 bytedance_comp 或 jiyuju 业务代码。

## 3. 本轮最有价值的 3 个候选改动

### 3.1 Agent session audit 标准化

价值：把当前已经存在的 task_intake、task_dispatcher、audit、checkpoint、tool request、artifact review 串成统一审计语言。

适合原因：低耦合，先做 schema 和文档即可，不需要改 executor 逻辑。

### 3.2 Project-level tool / MCP allowlist registry

价值：把 tool permission 从全局能力进一步细分为项目级策略，例如 control_layer、bytedance_comp、jiyuju 分别拥有不同工具权限。

适合原因：当前已有 project_profile、permission_policy、tool_source_registry，可以作为自然延伸。

注意：该方向涉及权限和工具调用，风险比普通文档更高，必须保留用户审批。

### 3.3 Daily research source evidence quality gate

价值：防止真实联网结果污染 backlog，确保每条建议都有来源类型、可信度和证据缺口。

适合原因：RC-4 / RC-5 候选阶段的关键问题正是“真实工具结果如何被安全吸收”。

## 4. 暂缓的候选改动

### Agent activity workbench card

有价值，但偏 UI 和可视化。当前控制层应优先完善审计标准、工具边界和证据质量，再做工作台展示。

### Governance policy views

有价值，但可能增加治理文档和视图复杂度。当前 permission_policy、tool source matrix、evolution ledger 已能支撑短期推进，可暂缓到 bytedance_comp 稳定后。

## 5. 证据缺口

本轮仍有明显证据缺口：

- 没有检查外部项目源码。
- 没有读取深度架构文档。
- 没有验证产品真实可用性。
- 没有用户案例或 issue 级证据。
- 没有比较不同方案的实现成本。
- 没有证明任何候选项适合立刻实现。

所以本轮结论只能进入候选审核，不能直接进入执行。

## 6. 为什么不直接执行

不直接执行，是为了继续守住控制层链路：

```text
artifact -> Codex evaluation -> backlog candidate -> user review -> proposal -> user approval -> task_plan -> execution
```

当前只有 artifact、Codex evaluation 和 backlog candidate。缺少：

- 用户逐条决策
- proposal
- allowed_files
- risk review
- task_plan
- execution approval

因此本轮没有，也不应该生成 executable task_plan。

## 7. 下一步用户应如何审核

用户可以对每个 candidate 选择：

- `accept_to_backlog`：接受进入 backlog，但仍不代表执行。
- `defer`：暂缓，后续再看。
- `reject`：拒绝，不再推进。
- `needs_more_evidence`：需要更多来源或更高质量证据。

建议优先审核：

1. Agent session audit 标准化
2. Project-level tool / MCP allowlist registry
3. Daily research source evidence quality gate

建议暂缓：

1. Agent activity workbench card
2. Governance policy views

最终提醒：进入 backlog 不等于已实现；生成 proposal 不等于已批准；写入 task_plan 不等于已执行；执行完成不等于 release。

## 深度评估补充

本轮已追加更适合学习和审核的深度材料：

- `runs/real-web-self-upgrade-001/source_deep_dive.md`：逐个解释 Cordum、Aberon、OperatorBoard、AgentOven、AutoDevOps、OCCP、Xians、Intellios、GovernsAI、FirstOps 的用途、原理、适配点、优点、风险和证据缺口。
- `runs/real-web-self-upgrade-001/candidate_deep_review.md`：逐个分析 5 个候选项的具体用途、被选中原因、工程原理、适配模块、优点、风险、最小安全落地方式和验收标准。
- `runs/real-web-self-upgrade-001/adoption_fit_scorecard.md`：用 7 个维度对 5 个候选项打分，帮助用户判断优先级。
- `runs/real-web-self-upgrade-001/user_learning_guide.md`：用学习材料形式解释 agent control plane、workflow governance、audit、permission、allowlist、checkpoint、observability 的意义。
- `runs/real-web-self-upgrade-001/review_decision_guide.md`：给出用户可复制的建议决策 JSON，并说明每种选择的后续含义。

这些补充文件仍然是 report_only。它们没有生成 proposal，没有生成 executable task_plan，没有修改控制层源码，也没有修改业务仓库。
