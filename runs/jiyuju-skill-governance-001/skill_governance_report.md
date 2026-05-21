# Skill 治理层封装报告

## 目标

本轮新增 Skill 治理层，让后续 Skill 安装、封装、启用都受 registry / permission / approval 约束。第一批本地控制层 Skill 只作为草案登记，不自动启用，也不进入吉鱼局业务执行。

## 已实现文件

- `orchestrator/registries/skill_registry.py`
- `orchestrator/skill_governance.py`
- `projects/control_layer/skills/*.json`
- `docs/SKILL_GOVERNANCE.md`
- `tests/test_skill_governance.py`

并扩展：

- `orchestrator/registries/__init__.py`
- `orchestrator/permissions.py`
- `schemas/permission_policy.schema.json`
- `projects/jiyuju/permission_policy.json`
- `tests/test_registries.py`

## 第一批 Skill 草案

| skill_id | 状态 | 风险 | 允许项目 | 说明 |
|---|---|---|---|---|
| `project_onboarding_shadow_gate` | draft | medium | control_layer, jiyuju | 项目影子接入检查 |
| `artifact_review_hub` | draft | medium | control_layer | Pro artifact 审核入口 |
| `architecture_backlog_triage` | draft | medium | control_layer | 架构 backlog 记录与状态流 |
| `jiyuju_path_confirmation` | draft | low | jiyuju | 吉鱼局只读路径确认 |
| `task_plan_draft_reviewer` | draft | medium | control_layer, jiyuju | task_plan 草案审查 |
| `skill_governance_packager` | draft | high | control_layer | Skill 草案封装治理 |

## 治理规则

Skill 草案默认可以：

- 读取控制层上下文。
- 生成 artifact。
- 生成 proposal 建议。

Skill 草案默认不可以：

- 生成可执行 task_plan。
- 修改代码。
- 调用 executor。
- 审批任务。
- 自动启用。

`enable` 默认需要用户审批。`execute`、`call_executor`、`modify_business_code`、`generate_executable_task_plan`、`approve` 默认禁止。

## 验证结果

`python -m orchestrator.skill_governance validate` 返回：

```json
{
  "ok": true,
  "skill_count": 6,
  "violations": []
}
```

对 `jiyuju_path_confirmation` 的启用评估返回 ask；对执行和调用 executor 返回 deny。说明 Skill 治理层不会把路径确认能力直接升级成业务执行能力。

## 当前状态

没有任何 Skill 被自动启用到吉鱼局业务执行。后续若要启用某个 Skill，必须先走用户审批，并且仍然必须遵守 task_plan、allowed_files、permission_policy、checkpoint、audit、approval。
