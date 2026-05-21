# Skill 启用状态矩阵

- 当前是否有 Skill 已启用到业务执行：no
- 当前是否有 Skill 可直接改业务代码：no
- 当前是否有 Skill 可调用 executor：no
- 当前是否有 Skill 可审批任务：no
- 外部 Skill 是否已安装：no

| skill_id | status | load_policy | review_only | execute | call_executor | approve | recommended |
| --- | --- | --- | --- | --- | --- | --- | --- |
| architecture_backlog_triage | draft | manual | True | deny | deny | deny | apply_level_1_review_only |
| artifact_review_hub | draft | manual | True | deny | deny | deny | apply_level_1_review_only |
| jiyuju_path_confirmation | draft | manual | True | deny | deny | deny | keep_disabled |
| karpathy-coding-discipline | draft | manual | True | deny | deny | deny | apply_level_1_review_only |
| project_onboarding_shadow_gate | draft | manual | True | deny | deny | deny | apply_level_1_review_only |
| skill_governance_packager | draft | manual | True | deny | deny | deny | keep_disabled |
| task_plan_draft_reviewer | draft | manual | True | deny | deny | deny | apply_level_1_review_only |

可申请 Level 1 review-only：architecture_backlog_triage, artifact_review_hub, karpathy-coding-discipline, project_onboarding_shadow_gate, task_plan_draft_reviewer
必须继续 disabled：jiyuju_path_confirmation, skill_governance_packager
未单独注册的命名 review skill：allowed-files-review, task-plan-risk-review