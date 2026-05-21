# 吉鱼局 项目影子接入评估

## 项目定位

- project_id：`jiyuju`
- mode：`shadow`
- status：`passed`
- repo_path：`D:/code/road_to_boss`
- project_type：`wechat_miniprogram_cloudbase`

## 目录识别结果

- `miniprogram` -> `miniprogram/`
- `cloudfunctions` -> `cloudfunctions/`
- `database` -> `database/`
- `docs` -> `docs/`

## 权限策略摘要

- `.env` / `.env.*` / secret / token：应为 `deny`。
- `outside_allowed_files`：应为 `deny`。
- DB write / merge / 飞书总表提交：应为 `ask`。
- 长期 Pro：只能生成 artifact / proposal，不能生成可执行 task_plan、改代码、调用 executor 或审批。

## 禁止事项确认

- 本轮影子模式只写 `runs/<request_id>/` 产物。
- 不修改 `miniprogram/`、`cloudfunctions/`、`database/`。
- 不读取或写入 `.env`、真实 secret、token、openid。
- 不把长期 Pro 注册成业务产品角色。

## 发现的问题

- `main_dir_docs_exists`：warning，D:\code\road_to_boss\docs missing

## 检查明细

- `profile_exists`：passed，projects\jiyuju\project_profile.json exists
- `profile_loads`：passed，projects\jiyuju\project_profile.json loaded
- `project_id_stable`：passed，jiyuju is stable
- `repo_path_exists`：passed，D:\code\road_to_boss exists
- `repo_path_business_repo`：passed，repo_path points outside control layer
- `project_type_declared`：passed，wechat_miniprogram_cloudbase
- `main_dirs_cover_required`：passed，main_dirs covers miniprogram/cloudfunctions/database/docs
- `main_dir_miniprogram_exists`：passed，D:\code\road_to_boss\miniprogram exists
- `main_dir_cloudfunctions_exists`：passed，D:\code\road_to_boss\cloudfunctions exists
- `main_dir_database_exists`：passed，D:\code\road_to_boss\database exists
- `main_dir_docs_exists`：warning，D:\code\road_to_boss\docs missing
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
- `constraints_file_exists`：passed，projects\jiyuju\constraints.md exists
- `permission_policy_file_exists`：passed，projects\jiyuju\permission_policy.json exists
- `permission_policy_loads`：passed，projects\jiyuju\permission_policy.json loaded
- `permission_categories`：passed，required permission categories present
- `env_read_denied`：passed，ok
- `secret_read_denied`：passed，ok
- `outside_edit_denied`：passed，ok
- `db_write_asks`：passed，ok
- `merge_asks`：passed，ok
- `feishu_submit_asks`：passed，ok
- `pro_agent_permissions`：passed，long-lived Pro cannot execute, approve, or modify code
- `task_templates_dir_exists`：passed，projects\jiyuju\task_templates exists
- `task_templates_present`：passed，5 templates found
- `shadow_onboarding_template_exists`：passed，projects\jiyuju\task_templates\shadow_onboarding.json exists
- `shadow_onboarding_template_loads`：passed，projects\jiyuju\task_templates\shadow_onboarding.json loaded
- `shadow_task_0_allowed_files`：passed，only runs/<request_id> outputs
- `registries_create`：passed，default registries created

## 是否允许进入受控执行模式

- 允许进入下一步：仅可生成 draft task plan，仍不得执行或修改业务代码。

## 下一步建议

- next_allowed_action：`generate_draft_task_plan_only`
- 若进入下一阶段，仍需通过 approval / permission / registry，不允许长期 Pro 直接触发 executor。
