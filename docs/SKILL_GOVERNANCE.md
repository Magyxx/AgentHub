# Skill 治理层

本层用于把本地控制层 Skill 纳入 registry / permission / approval 约束。它不是业务功能执行器，也不自动启用任何 Skill。

## 目标

- Skill 先登记为 `draft`。
- Skill 必须进入 `SkillRegistry` 后才能被治理层识别。
- Skill 的 install / package / enable / execute 行为必须经过 permission policy 判断。
- `enable` 默认需要用户审批。
- `execute`、`call_executor`、`modify_business_code`、`generate_executable_task_plan`、`approve` 默认禁止。
- 第一批本地 Skill 只作为控制层草案，不自动进入吉鱼局业务执行。

## 核心文件

- `orchestrator/registries/skill_registry.py`
- `orchestrator/skill_governance.py`
- `orchestrator/skill_backlog.py`
- `projects/control_layer/skill_backlog.jsonl`
- `projects/control_layer/skills/*.json`
- `projects/jiyuju/permission_policy.json`

## 第一批 Skill 草案

| skill_id | 状态 | 风险 | 说明 |
|---|---|---|---|
| `project_onboarding_shadow_gate` | draft | medium | 项目影子接入检查 |
| `artifact_review_hub` | draft | medium | Pro artifact 审核入口 |
| `architecture_backlog_triage` | draft | medium | 架构 backlog 记录与状态流 |
| `jiyuju_path_confirmation` | draft | low | 吉鱼局只读路径确认 |
| `task_plan_draft_reviewer` | draft | medium | task_plan 草案审查 |
| `skill_governance_packager` | draft | high | Skill 草案封装治理 |
| `karpathy-coding-discipline` | draft | medium | Karpathy 风格编码纪律，本地控制层草案 |

## 候选 Skill Backlog

`andrej-karpathy-skills` 当前只登记为候选记录：

- backlog：`projects/control_layer/skill_backlog.jsonl`
- 本地草案：`projects/control_layer/skills/karpathy-coding-discipline.json`
- 安装状态：`not_installed`
- 启用状态：`not_enabled`
- 允许项目：`control_layer`
- 字节比赛项目：可作为 review 阶段候选，但启用仍需审批，且不能执行、不能调用 executor、不能审批、不能生成可执行 task_plan
- 吉鱼局业务执行：不允许直接启用

该草案只把以下纪律作为控制层 review rubric：

- Think Before Coding：编码前暴露不确定性、歧义、取舍和风险。
- Simplicity First：用最小代码满足目标，不做未要求的抽象或功能。
- Surgical Changes：只改批准任务需要的文件，不顺手重构或格式化。
- Goal-Driven Execution：把任务转成可验证目标，并记录验证结果。

## 默认权限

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

## CLI

```powershell
python -m orchestrator.skill_governance list
python -m orchestrator.skill_governance validate
python -m orchestrator.skill_governance evaluate jiyuju_path_confirmation enable --project jiyuju
python -m orchestrator.skill_backlog list
python -m orchestrator.skill_backlog validate
```

## 吉鱼局边界

吉鱼局业务执行仍必须遵守：

- 不直接执行完整 MVP。
- 不绕过 task_plan、allowed_files、approval。
- 不让长期 Pro 直接执行任务。
- 不使用 Skill 自动修改 `miniprogram/`、`cloudfunctions/`、`database/`。
- 不读取 `.env`、secret、token、openid 或 `project.private.config.json`。

下一轮如果要使用 Skill，只能先提交 enable 审批，且审批通过后仍要通过普通 task_plan 和 allowed_files 约束。
