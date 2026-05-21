# karpathy-coding-discipline 候选 Skill 登记报告

## 结论

`andrej-karpathy-skills` 已作为候选 Skill 纳入控制层治理体系，但没有安装外部 Skill，没有修改吉鱼局业务仓库，也没有启用任何 Skill 到业务执行。

本轮封装的本地控制层 Skill 草案为：

- `karpathy-coding-discipline`

当前状态：

- backlog 状态：`converted_to_skill_draft`
- Skill 状态：`draft`
- load policy：`manual`
- 安装状态：`not_installed`
- 启用状态：`not_enabled`
- 允许项目：`control_layer`
- 吉鱼局业务执行：不允许直接启用

## 候选价值

该候选 Skill 将 Karpathy 风格 AI 编码纪律固化为控制层 review rubric：

- Think Before Coding：编码前暴露不确定性、歧义、取舍和风险。
- Simplicity First：用最小代码满足目标，不做未要求的抽象、配置化、扩展性和功能。
- Surgical Changes：只改任务要求的文件，不顺手重构、不顺手清理、不顺手格式化。
- Goal-Driven Execution：把任务转成可验证目标，记录 success_criteria、验证方式和结果。

## 治理边界

`karpathy-coding-discipline` 当前不能：

- 生成可执行 task_plan
- 修改代码
- 调用 executor
- 审批任务
- 自动启用
- 直接进入吉鱼局业务执行

后续如需启用，只能先进行用户审批；审批后仍必须经过 task_plan、allowed_files、checkpoint、audit、approval。

## 验证结果

`python -m orchestrator.skill_backlog validate`

```json
{
  "ok": true,
  "record_count": 1,
  "violations": []
}
```

`python -m orchestrator.skill_governance validate`

```json
{
  "ok": true,
  "skill_count": 7,
  "violations": []
}
```

对吉鱼局启用评估：

```json
{
  "skill_id": "karpathy-coding-discipline",
  "action": "enable",
  "decision": "deny",
  "approval_required": false,
  "status": "draft",
  "risk_level": "medium",
  "reasons": [
    "skill is not allowed for this project"
  ]
}
```

完整测试：

```text
python -m unittest discover -s tests
Ran 88 tests in 4.422s
OK
```
