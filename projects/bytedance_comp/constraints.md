# 字节比赛项目接入约束

## 当前阶段

当前只允许进入 shadow onboarding。控制层可以读取项目结构、README 和公开文档来生成接入评估，但不得修改业务代码、不得运行 executor 改业务文件、不得安装外部 Skill、不得启用 Skill 到业务执行。

## 项目定位

字节比赛项目位于 `D:/code/bytedance_comp`，当前形态是 ChatStage / AgentHub1 类网页多 Agent 协作平台。项目包含前端页面、本地 Python 服务、多 Agent 编排模块、工具脚本、文档和本地数据目录。

## 本轮允许

- 只读确认项目目录结构。
- 运行控制层 shadow onboarding。
- 生成控制层 runs 评估报告。
- 生成 Skill 启用分级计划。
- 将 review 阶段可用 Skill 仅列为计划，不自动启用。

## 本轮禁止

- 不修改 `D:/code/bytedance_comp` 下任何业务文件。
- 不运行 executor 改业务文件。
- 不启用任何 Skill 到业务执行。
- 不安装外部 Skill。
- 不让 `karpathy-coding-discipline` 生成可执行 task_plan。
- 不让任何 Skill 调用 executor。
- 不让任何 Skill 审批任务。
- 不读取 `.env`、secret、token、比赛平台凭据或用户隐私数据。
- 不接 LangGraph、Redis、Postgres、OpenHands、Claude Code executor、OpenCode executor。

## 长期 Pro 边界

长期 DeepSeek Pro 只能作为控制层研究员和评估输入源。长期 Pro 的输出必须经过：

artifact -> Codex evaluation -> backlog proposal -> user approval -> task_plan

长期 Pro 不能成为字节比赛项目业务产品角色，不能自动注册到前端角色卡、场景 preset、产品 Pro 工作台或产品长期记忆。

## Skill 边界

Skill 只能先进入 registry / backlog / review 计划。任何 Skill 的启用都必须经过 permission policy 和用户审批。即使 review 阶段启用，也只能生成审查报告或建议，不能调用 executor、不能修改业务代码、不能审批、不能生成可执行 task_plan。
