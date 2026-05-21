# 自升级产物 Codex Evaluation 模板

## 基本信息

- artifact_id:
- source_agent_id:
- title:
- evidence_level:
- mode:

## 评估结论

```json
{
  "artifact_id": "",
  "decision": "accept | partially_accept | reject | defer | learning_only",
  "risk_level": "low | medium | high",
  "fits_control_layer": true,
  "requires_user_approval": true,
  "evidence_gaps": [],
  "recommended_next_action": "create_backlog | learning_archive | defer | reject"
}
```

## 检查项

1. 是否适合当前控制层。
2. 是否破坏长期 Pro / 短期 executor 边界。
3. 是否涉及权限、审批、工具调用、executor、merge 或 DB write。
4. 是否应该进入 architecture_backlog。
5. 是否应该暂缓。
6. 是否需要用户审批。
7. 是否存在证据不足。
8. 是否只是学习材料，不适合实现。

## 风险分级

- low：学习材料、文档整理、无执行影响。
- medium：影响 artifact、backlog、工作台、调研流程。
- high：涉及权限、审批、executor、工具调用、merge、DB write、自动化启用。

## 决策规则

- high 风险必须 requires_user_approval=true。
- learning_only 只能进入学习归档或 deferred。
- create_backlog 之后仍需 proposal 和 user approval。
- 不允许 artifact 直接转换为可执行 task_plan。
