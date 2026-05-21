# V1.5.0 字节比赛项目接入 + Skill 启用分级计划

## 结论

字节比赛项目已接入控制层，并完成 shadow onboarding。当前状态为：

- project_id：`bytedance_comp`
- repo_path：`D:/code/bytedance_comp`
- shadow onboarding：passed
- next_allowed_action：`generate_draft_task_plan_only`

本轮没有修改字节比赛项目业务代码，没有安装外部 Skill，没有启用任何 Skill 到业务执行。

## 新增控制层配置

- `projects/bytedance_comp/project_profile.json`
- `projects/bytedance_comp/constraints.md`
- `projects/bytedance_comp/permission_policy.json`
- `projects/bytedance_comp/task_templates/shadow_onboarding.json`

## 控制层能力调整

`orchestrator/project_onboarding.py` 支持项目通过 `required_main_dirs` 声明自己的主目录集合。这样字节比赛项目不需要伪装成小程序项目，也不需要填写 `miniprogram/cloudfunctions/database/docs` 这套固定目录。

## Shadow Onboarding 结果

已生成：

- `runs/bytedance-comp-onboarding-001/project_audit.md`
- `runs/bytedance-comp-onboarding-001/project_audit.json`
- `runs/bytedance-comp-onboarding-001/audit.jsonl`

检查结果：

- `D:/code/bytedance_comp` 存在
- `multi_agent/` 存在
- `docs/` 存在
- `data/` 存在
- `tools/` 存在
- profile 中未发现 secret/token/openid 字段
- 长期 Pro 未被注册成业务产品角色
- permission policy 已阻断 secrets、业务编辑、DB write、Skill execution

## Skill 启用分级计划

已生成：

- `runs/bytedance-comp-onboarding-001/skill_enablement_plan.md`
- `runs/bytedance-comp-onboarding-001/skill_enablement_plan.json`

Review 阶段可申请启用，但仍需用户审批：

- `project_onboarding_shadow_gate`
- `task_plan_draft_reviewer`
- `karpathy-coding-discipline`

必须继续保持暂缓或禁用：

- `artifact_review_hub`
- `architecture_backlog_triage`
- `skill_governance_packager`
- `jiyuju_path_confirmation`

硬性禁止：

- 不安装外部 `andrej-karpathy-skills`
- 不让 `karpathy-coding-discipline` 生成可执行 task_plan
- 不让任何 Skill 调用 executor
- 不让任何 Skill 审批任务
- 不让任何 Skill 修改 `D:/code/bytedance_comp`
- 不读取 `.env`、secret、token、比赛平台凭据或用户隐私数据

## 验证结果

`python -m orchestrator.skill_governance validate`

```json
{
  "ok": true,
  "skill_count": 7,
  "violations": []
}
```

`karpathy-coding-discipline` 对字节比赛项目：

- enable：ask，需要用户审批
- execute：deny

完整测试：

```text
python -m unittest discover -s tests
Ran 93 tests in 4.260s
OK
```

## 下一步建议

下一步仍不要直接执行业务功能。建议只生成字节比赛项目的 draft task_plan 和评审文件，继续保持：

- draft_only
- 精确 allowed_files
- 不读取 secret / token / 本地 DB
- 不启用 Skill 到执行
- 不让长期 Pro 进入产品角色池
