# allowed_files 修订审查

## 结论

修订后的 task_plan 仍为 `draft_only`。未出现 `miniprogram/**`、`cloudfunctions/**`、`database/**` 等宽泛目录。`miniprogram/app.json` 已从三个页面任务中拆出，改为只由 `miniprogram-app-routes-001` 单独修改，路由冲突已在草案层面解决。

## 逐任务 allowed_files

| task_id | allowed_files | 路径状态 | 审查结论 |
|---|---|---|---|
| `docs-mvp-constraints-001` | `docs/MVP_CONSTRAINTS.md` | exists | 已在 V1.4.3 完成，本轮不再修改 |
| `database-items-schema-doc-001` | `database/items.schema.json`, `database/README.md` | 目录 exists，文件 missing | 可作为下一轮单独审批的低风险文档任务 |
| `cloud-items-function-001` | `cloudfunctions/items/index.js`, `cloudfunctions/items/package.json` | missing | 当前 blocked，需要用户确认是否新建 items 云函数 |
| `miniprogram-idle-list-page-001` | `miniprogram/pages/idle-list/index.*` | suggested_missing | 当前 blocked，建议新建闲置信息列表页，避免复用旧 `home` |
| `miniprogram-idle-publish-page-001` | `miniprogram/pages/idle-publish/index.*` | suggested_missing | 当前 blocked，建议新建发布页，避免复用旧 `submit` |
| `miniprogram-idle-detail-page-001` | `miniprogram/pages/idle-detail/index.*` | suggested_missing | 当前 blocked，建议新建详情页，避免复用旧 `detail` |
| `miniprogram-app-routes-001` | `miniprogram/app.json` | exists | 已独立拆分，避免多个页面任务共同写入 |
| `qa-mvp-boundary-review-001` | `runs/jiyuju-mvp-001/review_report.json` | generated run output | 只写运行报告，不写业务代码 |
| `manual-acceptance-checklist-001` | `runs/jiyuju-mvp-001/manual_acceptance_checklist.md` | generated run output | 只写验收清单 |

## 冲突检查

- 多个任务共同修改同一文件：无。
- `miniprogram/app.json` 冲突：已通过独立路由任务解决。
- 宽泛目录：无。
- 跨模块修改：无。每个任务只触及自身模块的精确文件。
- 需要拆分任务：前端路由已拆分；后续如果要替换旧 `home` / `submit` / `detail`，必须另起隔离改造任务。

## Skill allowed_files 边界

Skill 草案只登记在控制层，不拥有业务仓库 allowed_files。即使未来启用某个 Skill，也不能绕过 task_plan 的 allowed_files、permission_policy 和用户审批。

## 建议

下一轮优先只批准 `database-items-schema-doc-001`。该任务只创建数据库说明文档，不做真实写库或迁移，适合先固定信息撮合数据边界。
