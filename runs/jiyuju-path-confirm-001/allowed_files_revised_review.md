# 修订版 allowed_files 审查

## 结论

修订后的 task_plan 仍为 `draft_only`，没有宽泛 allowed_files。`miniprogram/app.json` 冲突已经在草案层面解决：页面任务不再修改 `app.json`，新增独立任务 `miniprogram-app-routes-001` 只负责路由注册。

## 每个任务的 allowed_files

| task_id | allowed_files | 路径状态 | 结论 |
|---|---|---|---|
| docs-mvp-constraints-001 | `docs/MVP_CONSTRAINTS.md` | exists | 已在 V1.4.3 完成 |
| database-items-schema-doc-001 | `database/items.schema.json`; `database/README.md` | files missing, parent exists | 可作为下一轮单独确认后执行 |
| cloud-items-function-001 | `cloudfunctions/items/index.js`; `cloudfunctions/items/package.json` | missing | 暂缓，需确认是否创建新 items 云函数目录 |
| miniprogram-idle-list-page-001 | `miniprogram/pages/idle-list/index.*` | suggested_missing | 暂缓，需确认新建页面策略 |
| miniprogram-idle-publish-page-001 | `miniprogram/pages/idle-publish/index.*` | suggested_missing | 暂缓，需确认新建页面策略 |
| miniprogram-idle-detail-page-001 | `miniprogram/pages/idle-detail/index.*` | suggested_missing | 暂缓，需确认新建页面策略 |
| miniprogram-app-routes-001 | `miniprogram/app.json` | exists | 已拆分为独立路由任务，暂缓 |
| qa-mvp-boundary-review-001 | `runs/jiyuju-mvp-001/review_report.json` | output path | 等实现任务完成后执行 |
| manual-acceptance-checklist-001 | `runs/jiyuju-mvp-001/manual_acceptance_checklist.md` | output path | 等 QA 审查完成后执行 |

## 多任务共同修改同一文件

已解决。

上一版中 `miniprogram/app.json` 被多个页面任务共同修改，存在并发和路由冲突。修订版中：

- 三个页面任务只修改各自页面目录。
- `miniprogram/app.json` 只由 `miniprogram-app-routes-001` 修改。

## 宽泛目录检查

未发现以下宽泛 allowed_files：

- `miniprogram/**`
- `cloudfunctions/**`
- `database/**`
- `docs/**`
- `**/*`

## 需要拆分或暂缓的任务

需要暂缓：

- `cloud-items-function-001`：`cloudfunctions/items/` 不存在，且现有云函数均偏回收流程。
- 三个小程序页面任务：原路径不存在，现有 `home/submit/detail` 均有旧回收流程痕迹。
- `miniprogram-app-routes-001`：必须等页面路径确认后再注册。

可考虑下一轮单独执行：

- `database-items-schema-doc-001`

理由是该任务只创建 schema/README 文档，路径精确，不触发真实数据库写入。
