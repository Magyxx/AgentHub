# allowed_files 审查

## 结论

草案未使用宽泛业务写入范围。没有 `app.js`、`server.py`、`multi_agent/**`、`tools/**` 或 `data/**` 作为允许写入目标。后续任何真实执行仍需用户审批。

## 逐任务审查

| task_id | allowed_files | 结论 |
|---|---|---|
| `bytedance-comp-scope-doc-001` | `docs/COMPETITION_SCOPE_AND_BOUNDARIES.md` | 精确文档文件，可作为下一轮低风险首任务 |
| `bytedance-comp-architecture-map-001` | `runs/bytedance-comp-review-001/architecture_map.md`, `architecture_map.json` | 只写 runs 报告 |
| `bytedance-comp-skill-review-001` | `runs/bytedance-comp-review-001/skill_review.md`, `skill_review.json` | 只写 runs 报告 |
| `bytedance-comp-risk-review-001` | `runs/bytedance-comp-review-001/risk_review.md`, `risk_review.json` | 只写 runs 报告 |
| `bytedance-comp-acceptance-checklist-001` | `docs/NEXT_REVIEW_ACCEPTANCE_CHECKLIST.md` | 文档任务，但依赖前置审查通过后再批准 |

## 禁止项确认

- 未允许写入 `app.js`。
- 未允许写入 `server.py`。
- 未允许写入 `multi_agent/**`。
- 未允许写入 `tools/**`。
- 未允许读取或写入 `data/pro_agents.db`。
- 未允许读取 secret、token、credential、private 文件。

## 需要继续等待确认的路径

如果未来进入真实功能开发，必须重新确认并拆分精确路径，不能直接把下列路径作为宽泛 allowed_files：

- `multi_agent/**`
- `docs/**`
- `data/**`
- 项目根目录 `*.js`

## 建议

下一轮只执行 `bytedance-comp-scope-doc-001`，先把边界文档落地。后续架构映射和风险审查仍应只写 runs 产物。
