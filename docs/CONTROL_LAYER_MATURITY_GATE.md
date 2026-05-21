# 控制层成熟度闸门

## 目标

在继续推进业务项目之前，控制层需要证明以下闭环可运行：

1. Project onboarding
2. Permission / approval
3. Artifact -> evaluation -> backlog -> proposal
4. Daily research
5. Skill governance
6. Registry / module swap
7. Checkpoint / audit
8. Workbench review visibility
9. bytedance_comp 内容开发准备度

## 命令

```powershell
python -m orchestrator.maturity_gate run
```

## 输出

```text
runs/control-layer-maturity-001/maturity_gate_report.md
runs/control-layer-maturity-001/maturity_gate_report.json
```

## 结论枚举

- A. 可以明天在评分标准公布后正式推进 bytedance_comp 内容。
- B. 可以推进，但必须先补某些控制层缺口。
- C. 暂停业务推进，继续修控制层。

本闸门只判断控制层是否具备受控推进能力，不替代用户对具体业务 task_plan 的审批。
