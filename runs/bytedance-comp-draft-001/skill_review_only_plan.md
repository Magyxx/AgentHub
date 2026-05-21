# Review-Only Skill 审查申请

## 结论

本轮没有启用任何 Skill，也没有安装外部 Skill。这里生成的是 review-only 申请与审查计划，用于用户后续决定是否允许这些 Skill 参与“审查材料生成”，不是业务执行。

## 可申请 Review-Only 的 Skill

| skill_id | enable | execute | call_executor | approve | 用途 |
|---|---|---|---|---|---|
| `project_onboarding_shadow_gate` | ask | deny | deny | deny | 复检 shadow onboarding 与 audit |
| `task_plan_draft_reviewer` | ask | deny | deny | deny | 审查 task_plan 草案的 allowed_files、风险和审批 |
| `karpathy-coding-discipline` | ask | deny | deny | deny | 用 Karpathy 编码纪律检查是否过度设计、改动是否外溢、验证是否明确 |

## 不进入本项目的 Skill

- `skill_governance_packager`：高风险封装能力，字节比赛项目禁用。
- `jiyuju_path_confirmation`：仅适用于吉鱼局。
- `artifact_review_hub`、`architecture_backlog_triage`：暂缓，仅保留在控制层自升级链路。

## 硬性边界

- 不安装外部 `andrej-karpathy-skills`。
- 不启用任何 Skill 到业务执行。
- 不让 Skill 调用 executor。
- 不让 Skill 审批任务。
- 不让 Skill 生成可执行 task_plan。
- 不让 Skill 修改 `D:/code/bytedance_comp`。

## Karpathy Rubric 用法

本轮只把 `karpathy-coding-discipline` 作为审查标准：

- Think Before Coding：草案必须暴露不确定性、风险和取舍。
- Simplicity First：下一步优先文档/审查任务，不直接做复杂功能。
- Surgical Changes：每个任务必须使用精确 allowed_files。
- Goal-Driven Execution：每个任务必须有 success_criteria 和验证产物。
