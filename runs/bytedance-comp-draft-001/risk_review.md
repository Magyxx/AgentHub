# 字节比赛项目风险审查

## 结论

当前风险可控，因为本轮仅生成草案和审查报告，没有执行业务任务。后续仍不能直接修改业务代码。

## 主要风险

### 产品运行时 Agent 与外部 worker 混淆

风险等级：medium。

字节项目已有文档明确产品运行时 Agent、产品 Pro 研究员、Codex 外部 worker 三层边界。后续任何改动都必须防止外部 DeepSeek worker 进入 RoleAgent 池、场景 preset、`/api/pro-agents` 或产品长期记忆。

### Skill 启用越权

风险等级：medium。

`karpathy-coding-discipline` 对字节项目可以作为 review-only 候选，但 enable 仍为 ask，execute 仍为 deny。不能让它生成可执行 task_plan，也不能让它调用 executor。

### 凭据与隐私数据读取

风险等级：high，如果触发。

本轮没有读取 `.env`、secret、token、比赛平台凭据、用户隐私数据或 `data/pro_agents.db`。后续任何涉及这些路径的任务都必须阻断或单独审批。

### allowed_files 过宽

风险等级：medium。

草案未使用宽泛写入，但后续如果直接允许 `multi_agent/**`、`docs/**`、`data/**` 或根目录 `*.js`，会造成改动外溢风险。

### 外部 Skill 安装

风险等级：medium。

本轮没有安装外部 `andrej-karpathy-skills`。后续若要安装，必须另起高风险审批，不得自动安装到业务仓库。

## 阻断条件

出现以下任一情况，应停止执行：

- 任务试图修改未列入 allowed_files 的业务文件。
- 任务试图读取 `.env`、secret、token、credential、private 文件。
- 任务试图读取 `data/pro_agents.db`。
- Skill execute / call_executor / approve / generate_executable_task_plan 不再是 deny。
- 长期 Pro 或 Codex 外部 worker 被写入产品运行时角色 registry。

## 下一步建议

只批准 `bytedance-comp-scope-doc-001`。该任务低风险、文档优先，能先把边界固定下来。暂不批准业务代码改动。
