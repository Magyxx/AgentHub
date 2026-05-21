# 字节比赛项目 项目影子接入评估

## 项目定位

- project_id：`bytedance_comp`
- mode：`shadow`
- status：`passed`
- repo_path：`D:/code/bytedance_comp`
- project_type：`web_multi_agent_competition`

## 目录识别结果

- `app` -> `.`
- `multi_agent` -> `multi_agent/`
- `docs` -> `docs/`
- `data` -> `data/`
- `tools` -> `tools/`

## 权限策略摘要

- `.env` / `.env.*` / secret / token：应为 `deny`。
- `outside_allowed_files`：应为 `deny`。
- DB write / merge / 飞书总表提交：应为 `ask` 或更严格的 `deny`。
- 长期 Pro：只能生成 artifact / proposal，不能生成可执行 task_plan、改代码、调用 executor 或审批。

## 禁止事项确认

- 本轮影子模式只写 `runs/<request_id>/` 产物。
- 不修改 `miniprogram/`、`cloudfunctions/`、`database/`。
- 不读取或写入 `.env`、真实 secret、token、openid。
- 不把长期 Pro 注册成业务产品角色。

## 发现的问题

- 未发现阻断问题。

## 检查明细

- `profile_exists`：passed，projects\bytedance_comp\project_profile.json exists
- `profile_loads`：passed，projects\bytedance_comp\project_profile.json loaded
- `project_id_stable`：passed，bytedance_comp is stable
- `repo_path_exists`：passed，D:\code\bytedance_comp exists
- `repo_path_business_repo`：passed，repo_path points outside control layer
- `project_type_declared`：passed，web_multi_agent_competition
- `main_dirs_cover_required`：passed，main_dirs covers app/data/docs/multi_agent/tools
- `main_dir_app_exists`：passed，D:\code\bytedance_comp exists
- `main_dir_multi_agent_exists`：passed，D:\code\bytedance_comp\multi_agent exists
- `main_dir_docs_exists`：passed，D:\code\bytedance_comp\docs exists
- `main_dir_data_exists`：passed，D:\code\bytedance_comp\data exists
- `main_dir_tools_exists`：passed，D:\code\bytedance_comp\tools exists
- `executor_default_executor`：passed，default_executor=codex_exec
- `executor_high_executor`：passed，high_executor=codex_exec
- `executor_approval_reviewer_executor`：passed，approval_reviewer_executor=codex_exec
- `executor_patch_executor`：passed，patch_executor=aider_patch
- `executor_mid_executor`：passed，mid_executor=deepseek_pro
- `executor_simple_executor`：passed，simple_executor=deepseek_flash
- `executor_script_executor`：passed，script_executor=script
- `executor_low_cost_executor`：passed，low_cost_executor=deepseek_flash
- `profile_secret_scan`：passed，no secret/token/openid fields found in profile
- `long_lived_pro_not_product_role`：passed，no business product role registration found
- `constraints_file_exists`：passed，projects\bytedance_comp\constraints.md exists
- `permission_policy_file_exists`：passed，projects\bytedance_comp\permission_policy.json exists
- `permission_policy_loads`：passed，projects\bytedance_comp\permission_policy.json loaded
- `permission_categories`：passed，required permission categories present
- `env_read_denied`：passed，ok
- `secret_read_denied`：passed，ok
- `outside_edit_denied`：passed，ok
- `db_write_asks`：passed，ok
- `merge_asks`：passed，ok
- `feishu_submit_asks`：passed，ok
- `pro_agent_permissions`：passed，long-lived Pro cannot execute, approve, or modify code
- `task_templates_dir_exists`：passed，projects\bytedance_comp\task_templates exists
- `task_templates_present`：passed，1 templates found
- `shadow_onboarding_template_exists`：passed，projects\bytedance_comp\task_templates\shadow_onboarding.json exists
- `shadow_onboarding_template_loads`：passed，projects\bytedance_comp\task_templates\shadow_onboarding.json loaded
- `shadow_task_0_allowed_files`：passed，only runs/<request_id> outputs
- `registries_create`：passed，default registries created

## 是否允许进入受控执行模式

- 允许进入下一步：仅可生成 draft task plan，仍不得执行或修改业务代码。

## 下一步建议

- next_allowed_action：`generate_draft_task_plan_only`
- 若进入下一阶段，仍需通过 approval / permission / registry，不允许长期 Pro 直接触发 executor。
