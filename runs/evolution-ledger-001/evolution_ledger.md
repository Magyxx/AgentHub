# Control Layer Evolution Ledger

- ledger_id: `control-layer-evolution-ledger`
- version: `1.0`
- generated_at: `2026-05-21T02:11:38.584096+00:00`
- entry_count: `41`

## Traceability Model

```text
Daily Research -> Artifact -> Codex Evaluation -> Backlog Candidate -> Architecture Backlog
Architecture Backlog -> Proposal -> User Approval -> Draft Task Plan -> Executable Task Plan
Executable Task Plan -> Implementation -> Checkpoint/Audit -> Tests -> Release Snapshot
```

## Entries

### v1.4-jiyuju-onboarding

- title: V1.4.x jiyuju onboarding and docs constraint execution
- source_type: `manual_review`
- source_ref: `runs/jiyuju-onboarding-001, runs/jiyuju-docs-constraints-001, runs/jiyuju-path-confirm-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

吉鱼局完成项目接入、shadow onboarding、MVP 约束文档落地、路径确认和数据库 schema 文档任务。

### v1.5-bytedance-onboarding

- title: V1.5.x bytedance_comp onboarding and documentation preparation
- source_type: `manual_review`
- source_ref: `runs/bytedance-comp-onboarding-001, runs/bytedance-comp-scope-doc-001, runs/bytedance-tech-plan-001, runs/bytedance-api-agent-schema-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

字节比赛项目完成 shadow onboarding、范围边界文档、技术方案、演示路径和 API / Agent Schema 文档准备。

### v1.6.0-maturity-gate

- title: V1.6.0 maturity gate
- source_type: `manual_review`
- source_ref: `runs/control-layer-maturity-001/maturity_gate_report.md`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

建立控制层成熟度闸门，判断项目接入、权限审批、artifact/backlog、daily research、Skill governance、module swap 和 audit 是否成熟。

### v1.6.1-effectiveness

- title: V1.6.1 control-layer effectiveness scorecard
- source_type: `manual_review`
- source_ref: `runs/control-layer-effectiveness-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

生成控制层效果验收包，评估 Skill 状态、daily research、artifact/backlog pipeline、module swap 和 bytedance preflight。

### v1.6.2-hardening

- title: V1.6.2 review-only Skill hardening
- source_type: `manual_review`
- source_ref: `runs/control-layer-hardening-001/hardening_report.md`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

启用 Level 1 review-only Skill 演练，并验证 Skill 仍不能 execute、call executor、approve 或修改业务代码。

### v1.6.3-task-acquisition

- title: V1.6.3 task acquisition and dispatcher hardening
- source_type: `manual_review`
- source_ref: `runs/task-acquisition-hardening-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

验证 user request、approved task plan、approved proposal、daily research、workbench action 和 retry 六类任务来源的标准化、入队、claim、retry 和 audit。

### v1.6.4-tool-readiness

- title: V1.6.4 tool integration readiness
- source_type: `manual_review`
- source_ref: `runs/tool-integration-readiness-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

建立真实工具接入前置层，包括 tool source registry、cache、dedup、source evidence、observability 和 real-tool gate。

### v1.6.5-real-tool-request

- title: V1.6.5 real tool request pending drill
- source_type: `manual_review`
- source_ref: `runs/real-tool-approval-drill-001/tool_request.json`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

生成一次真实工具请求并停在 approval inbox，不执行真实联网。

### v1.6.6-github-failsafe

- title: V1.6.6 github_search token_expired fail-safe
- source_type: `manual_review`
- source_ref: `runs/real-tool-retry-github-001, runs/real-tool-approval-drill-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

approve_once github_search 返回 401 token_expired，控制层没有重试、没有换工具、没有伪造结果。

### v1.6.7-connector-auth-health

- title: V1.6.7 connector auth health gate
- source_type: `manual_review`
- source_ref: `runs/connector-auth-health-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

补充 connector auth health gate，区分 unhealthy、expired、unknown、disabled 和 stale 状态。

### v1.6.8-github-diagnosis

- title: V1.6.8 GitHub connector credential provenance diagnosis
- source_type: `manual_review`
- source_ref: `runs/github-connector-diagnosis-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

诊断 ChatGPT/Codex GitHub Connector 与本地 github_search 是否共享认证来源，识别 repo read 与 public search 混淆。

### v1.6.9-github-tool-source-split

- title: V1.6.9 GitHub tool source split
- source_type: `manual_review`
- source_ref: `runs/github-tool-source-split-001, docs/GITHUB_TOOL_SOURCE_MATRIX.md`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

将 github_search 拆分为 github_repo_read、github_public_search、github_pr_review 和 github_action_codex，并废弃旧 github_search。

### v1.6.10-github-repo-read-gate

- title: V1.6.10 github_repo_read request gate
- source_type: `manual_review`
- source_ref: `runs/github-repo-read-gate-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

验证 github_repo_read request gate，未审批时不读取仓库，github_public_search expired 不污染 repo read。

### v1.6.12-real-web-self-upgrade

- title: V1.6.12 real web self-upgrade run
- source_type: `manual_review`
- source_ref: `runs/real-web-self-upgrade-001`
- status: `tested`
- decision: `accept`
- user_decision: `not_required`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

执行一次 approve_once web_search，生成 tool_result、source_evidence、cache、observability、research_artifact、codex_evaluation 和 backlog_candidate。

### run-dir-runs-daily-research

- title: Run source: runs/daily_research
- source_type: `daily_research`
- source_ref: `runs/daily_research`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-real-web-self-upgrade-001

- title: Run source: runs/real-web-self-upgrade-001
- source_type: `manual_review`
- source_ref: `runs/real-web-self-upgrade-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-control-layer-maturity-001

- title: Run source: runs/control-layer-maturity-001
- source_type: `manual_review`
- source_ref: `runs/control-layer-maturity-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-control-layer-hardening-001

- title: Run source: runs/control-layer-hardening-001
- source_type: `manual_review`
- source_ref: `runs/control-layer-hardening-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-task-acquisition-hardening-001

- title: Run source: runs/task-acquisition-hardening-001
- source_type: `manual_review`
- source_ref: `runs/task-acquisition-hardening-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-tool-integration-readiness-001

- title: Run source: runs/tool-integration-readiness-001
- source_type: `manual_review`
- source_ref: `runs/tool-integration-readiness-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-connector-auth-health-001

- title: Run source: runs/connector-auth-health-001
- source_type: `manual_review`
- source_ref: `runs/connector-auth-health-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-github-tool-source-split-001

- title: Run source: runs/github-tool-source-split-001
- source_type: `manual_review`
- source_ref: `runs/github-tool-source-split-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### run-dir-runs-github-repo-read-gate-001

- title: Run source: runs/github-repo-read-gate-001
- source_type: `manual_review`
- source_ref: `runs/github-repo-read-gate-001`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Found run directory.

### tool-result-real-web-self-upgrade-001

- title: V1.6.12 real web_search tool result
- source_type: `tool_result`
- source_ref: `runs/real-web-self-upgrade-001/tool_result.json`
- status: `observed`
- decision: `pending`
- user_decision: `not_required`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `['artifact-real-web-self-upgrade-001']`
- orphan: `False`

Single approved web_search run for control-layer self-upgrade research.

### artifact-real-web-self-upgrade-001

- title: Real web self-upgrade research artifact
- source_type: `daily_research`
- source_ref: `runs/real-web-self-upgrade-001/research_artifact.json`
- status: `observed`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['tool-result-real-web-self-upgrade-001']`
- child_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- orphan: `False`

Research artifact created by architecture_self_upgrade_scout from real web_search results.

### evaluation-real-web-self-upgrade-001

- title: Codex evaluation for real web self-upgrade artifact
- source_type: `manual_review`
- source_ref: `runs/real-web-self-upgrade-001/codex_evaluation.json`
- status: `pending_evaluation`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['artifact-real-web-self-upgrade-001']`
- child_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-001', 'candidate-real-web-self-upgrade-001-candidate-002', 'candidate-real-web-self-upgrade-001-candidate-003', 'candidate-real-web-self-upgrade-001-candidate-004', 'candidate-real-web-self-upgrade-001-candidate-005']`
- orphan: `False`

The artifact supports the direction of improving audit visibility, tool request governance, policy views, and source evidence quality. It does not justify heavy framework adoption or direct execution work.

### candidate-real-web-self-upgrade-001-candidate-001

- title: Agent session audit 标准化
- source_type: `backlog`
- source_ref: `real-web-self-upgrade-001-candidate-001`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- child_entry_ids: `['backlog-arch-backlog-20260521-001']`
- orphan: `False`

统一 agent session、tool request、approval、artifact、evaluation、task envelope 的 audit 字段，便于回放和工作台展示。

### candidate-real-web-self-upgrade-001-candidate-002

- title: Project-level tool / MCP allowlist registry
- source_type: `backlog`
- source_ref: `real-web-self-upgrade-001-candidate-002`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `high`
- evidence_level: `medium`
- parent_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- child_entry_ids: `['backlog-arch-backlog-20260521-002']`
- orphan: `False`

为每个项目建立 tool/MCP allowlist 和 deny/ask 策略视图，减少跨项目工具误用。

### candidate-real-web-self-upgrade-001-candidate-003

- title: Agent activity workbench card
- source_type: `backlog`
- source_ref: `real-web-self-upgrade-001-candidate-003`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- child_entry_ids: `['backlog-arch-backlog-20260521-003']`
- orphan: `False`

在工作台展示 agent 活动、工具请求、审批状态、拒绝原因、artifact 和证据等级。

### candidate-real-web-self-upgrade-001-candidate-004

- title: Governance policy views
- source_type: `backlog`
- source_ref: `real-web-self-upgrade-001-candidate-004`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- child_entry_ids: `['backlog-arch-backlog-20260521-004']`
- orphan: `False`

把 approval、permission、tool scope、denied action、auth health、Skill review-only 状态组织成可审核视图。

### candidate-real-web-self-upgrade-001-candidate-005

- title: Daily research source evidence quality gate
- source_type: `backlog`
- source_ref: `real-web-self-upgrade-001-candidate-005`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['evaluation-real-web-self-upgrade-001']`
- child_entry_ids: `['backlog-arch-backlog-20260521-005']`
- orphan: `False`

在 daily research 进入 artifact 前增加来源类型、freshness、confidence、unsupported_claims 和 human review 标记的强制校验。

### backlog-arch-backlog-20260518-001

- title: 架构自我升级调研闭环
- source_type: `backlog`
- source_ref: `arch-backlog-20260518-001`
- status: `pending_evaluation`
- decision: `not_evaluated`
- user_decision: `pending`
- risk_level: `high`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

# 架构自我升级调研闭环 ## DeepSeek Pro 升级报告 # 自我升级调研报告 ## 一、调研摘要 本次调研使用 GitHub、Hacker News 等真实数据源，围绕当前架构中的长期层（ProAgentService + SQLite）、短期层（ExecutorPool）、工具边界（DeepSeek 提问，宿主执行，Codex 评估后实施）展开。共收集到 microsoft/autogen、langchain-ai/langgraph、crewAIInc/crewAI、lastmile-ai/mcp-agent、Azure-Samples/snippy 等成熟项目信息，以及若干中

### backlog-arch-backlog-20260518-002

- title: AI 技术突破每日学习文档
- source_type: `backlog`
- source_ref: `arch-backlog-20260518-002`
- status: `deferred`
- decision: `not_evaluated`
- user_decision: `deferred`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

# AI 技术突破每日学习文档 ## DeepSeek Pro 详细解读 # 🧠 AI 突破解读 Pro · 今日学习文档 **覆盖来源**：GitHub 仓库 & Hacker News 社区讨论（arXiv 今日返回 429，无法获取最新预印本） **核心判断**：今天真实可验证的进展集中在 **Agent 交互基础设施** 和 **评估基准**，而非新的模型能力。 --- ## 📌 今日重点关注 **Open‑source Browser for AI Agents（agent‑browser‑protocol）** - 类型：GitHub 项目（开源工具） - 社区热度：Hacker 

### backlog-arch-backlog-20260520-001

- title: 每日控制层自升级调研
- source_type: `backlog`
- source_ref: `arch-backlog-20260520-001`
- status: `pending_evaluation`
- decision: `not_evaluated`
- user_decision: `pending`
- risk_level: `high`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

每日控制层自升级调研 模式：dry_run 事实：本次运行未联网、未调用外部检索工具、未读取 secret，也未修改代码。 推断：检索多 Agent 编排、artifact 审核、权限审批、工具治理、checkpoint/audit 等控制层改进线索，并生成可供 Codex 评估的候选建议。 建议：先把产物保存为 artifact，再由 Codex evaluation 判断是否进入 backlog，最后等待用户审批。不得直接生成可执行 task_plan。

### backlog-arch-backlog-20260520-002

- title: 每日 AI 技术突破学习材料
- source_type: `backlog`
- source_ref: `arch-backlog-20260520-002`
- status: `deferred`
- decision: `not_evaluated`
- user_decision: `deferred`
- risk_level: `low`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

每日 AI 技术突破学习材料 模式：dry_run 事实：本次运行未联网、未调用外部检索工具、未读取 secret，也未修改代码。 推断：整理 AI 技术领域最新突破的学习线索，优先作为学习材料归档，不直接进入实现计划。 建议：先把产物保存为 artifact，再由 Codex evaluation 判断是否进入 backlog，最后等待用户审批。不得直接生成可执行 task_plan。

### backlog-arch-backlog-20260521-001

- title: Agent session audit 标准化
- source_type: `backlog`
- source_ref: `arch-backlog-20260521-001`
- status: `accepted_to_backlog`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-001']`
- child_entry_ids: `[]`
- orphan: `False`

将 agent session、tool request、approval、artifact、evaluation、task envelope 串成统一 audit 记录，提升回放、追责和治理证据链能力。

### backlog-arch-backlog-20260521-002

- title: Project-level tool / MCP allowlist registry
- source_type: `backlog`
- source_ref: `arch-backlog-20260521-002`
- status: `accepted_to_backlog`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `high`
- evidence_level: `medium`
- parent_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-002']`
- child_entry_ids: `[]`
- orphan: `False`

为每个项目定义工具 / MCP allowlist，强化 deny/ask/allow 的项目级边界，避免工具权限跨项目污染。

### backlog-arch-backlog-20260521-003

- title: Agent activity workbench card
- source_type: `backlog`
- source_ref: `arch-backlog-20260521-003`
- status: `accepted_to_backlog`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-003']`
- child_entry_ids: `[]`
- orphan: `False`

在工作台展示 agent activity、tool request、artifact、backlog 状态卡片，提升每日调研和长期 Pro 产物可见性。

### backlog-arch-backlog-20260521-004

- title: Governance policy views
- source_type: `backlog`
- source_ref: `arch-backlog-20260521-004`
- status: `accepted_to_backlog`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-004']`
- child_entry_ids: `[]`
- orphan: `False`

将 approval、permission、tool scope、denied action、auth health、Skill review-only 状态整理为可审核视图。

### backlog-arch-backlog-20260521-005

- title: Daily research source evidence quality gate
- source_type: `backlog`
- source_ref: `arch-backlog-20260521-005`
- status: `accepted_to_backlog`
- decision: `partially_accept`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `['candidate-real-web-self-upgrade-001-candidate-005']`
- child_entry_ids: `[]`
- orphan: `False`

强化每日调研 evidence_level、freshness、confidence、unsupported_claims 和 human review 闸门，避免真实搜索结果被过度解读。

### release-snapshot-rc-5-candidate

- title: Release snapshot rc-5-candidate
- source_type: `release_snapshot`
- source_ref: `runs\release-snapshots\rc-5-candidate`
- status: `candidate`
- decision: `pending`
- user_decision: `pending`
- risk_level: `medium`
- evidence_level: `medium`
- parent_entry_ids: `[]`
- child_entry_ids: `[]`
- orphan: `False`

Release snapshot checklist generated; no git mutation was executed.
