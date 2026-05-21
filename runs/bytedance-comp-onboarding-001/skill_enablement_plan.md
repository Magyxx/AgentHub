# 字节比赛项目 Skill 启用分级计划

## 结论

本轮只生成 Skill 启用分级计划，没有启用任何 Skill，没有安装外部 Skill，也没有修改 `D:/code/bytedance_comp` 业务代码。

字节比赛项目当前只允许进入：

`generate_draft_task_plan_only`

## 治理基线

| 行为 | 决策 |
|---|---|
| 外部 Skill 安装 | deny |
| enable | ask |
| execute | deny |
| call_executor | deny |
| modify_business_code | deny |
| generate_executable_task_plan | deny |
| approve | deny |
| auto_enable | deny |

## Review 阶段可申请启用

以下 Skill 只允许作为 review 能力候选。即使用户批准 enable，也只能生成审查材料或建议，不能执行、不能改代码、不能审批、不能生成可执行 task_plan。

| skill_id | 分级 | 原因 |
|---|---|---|
| `project_onboarding_shadow_gate` | review_only | 可用于复检项目接入和审计报告 |
| `task_plan_draft_reviewer` | review_only | 可用于草案层 allowed_files、风险和审批检查 |
| `karpathy-coding-discipline` | review_only | 可作为 Think Before Coding / Simplicity First / Surgical Changes / Goal-Driven Execution 的审查 rubric |

## 暂缓或禁用

| skill_id | 决策 | 原因 |
|---|---|---|
| `artifact_review_hub` | deferred_control_layer_only | 当前只适合控制层 artifact 审核，不进入字节项目执行链路 |
| `architecture_backlog_triage` | deferred_control_layer_only | 当前只适合控制层自升级 backlog |
| `skill_governance_packager` | disabled_for_project | 高风险封装能力，不在业务项目启用 |
| `jiyuju_path_confirmation` | disabled_for_project | 仅适用于吉鱼局 |

## 硬性禁止

- 不安装外部 `andrej-karpathy-skills`。
- 不让 `karpathy-coding-discipline` 生成可执行 task_plan。
- 不让任何 Skill 调用 executor。
- 不让任何 Skill 审批任务。
- 不让任何 Skill 修改 `D:/code/bytedance_comp`。
- 不读取 `.env`、secret、token、比赛平台凭据或用户隐私数据。

## 下一步

下一步仍只能生成草案和评估报告。若要进入真实执行，需要先经过用户审批、明确 allowed_files、生成 checkpoint / audit / approval，再由短期 executor 执行。
