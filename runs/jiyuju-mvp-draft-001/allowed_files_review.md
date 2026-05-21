# 吉鱼局 MVP 草案 allowed_files 审查

## 1. 每个 task 的 allowed_files 清单

| task_id | allowed_files | 模块归属 |
|---|---|---|
| docs-mvp-constraints-001 | `docs/MVP_CONSTRAINTS.md` | 业务项目文档 |
| cloud-items-function-001 | `cloudfunctions/items/index.js`; `cloudfunctions/items/package.json` | 云函数 |
| database-items-schema-doc-001 | `database/items.schema.json`; `database/README.md` | 数据库 schema 文档 |
| miniprogram-publish-page-001 | `miniprogram/pages/publish/index.wxml`; `index.wxss`; `index.js`; `index.json`; `miniprogram/app.json` | 小程序发布页 |
| miniprogram-list-page-001 | `miniprogram/pages/index/index.wxml`; `index.wxss`; `index.js`; `index.json`; `miniprogram/app.json` | 小程序首页 |
| miniprogram-detail-page-001 | `miniprogram/pages/item-detail/index.wxml`; `index.wxss`; `index.js`; `index.json`; `miniprogram/app.json` | 小程序详情页 |
| qa-mvp-boundary-review-001 | `runs/jiyuju-mvp-001/review_report.json` | 审查产物 |
| manual-acceptance-checklist-001 | `runs/jiyuju-mvp-001/manual_acceptance_checklist.md` | 人工验收产物 |

## 2. 是否属于对应业务模块

当前每个 allowed_file 都属于任务对应模块：

- 文档任务只写 `docs/MVP_CONSTRAINTS.md`。
- 云函数任务只写 `cloudfunctions/items/` 下两个精确文件。
- 数据说明任务只写 `database` 下 schema 和 README。
- 前端任务只写各自页面目录和 `miniprogram/app.json`。
- QA 任务只写 `runs/jiyuju-mvp-001/` 下审查产物。

## 3. 是否存在宽泛目录

不存在宽泛目录。

本草案没有使用：

- `miniprogram/**`
- `cloudfunctions/**`
- `database/**`
- `docs/**`
- `**/*`

这符合当前 `generate_draft_task_plan_only` 阶段的安全边界。

## 4. 是否存在跨模块修改

存在一个可控的跨页面共享文件：

- `miniprogram/app.json`

它被三个前端页面任务共同列入 allowed_files，原因是页面路由注册通常需要修改 `app.json`。这不是宽泛路径，但会造成任务并发冲突。执行时应串行处理三个页面任务，或在草案修订时拆出：

`miniprogram-app-routes-001`

该独立任务只负责注册发布页、首页和详情页路由。

## 5. 是否存在应该拆分的任务

建议拆分或人工确认的点：

- `cloud-items-function-001`：如果现有仓库没有 `cloudfunctions/items/` 组织方式，应先创建路径确认任务，而不是自动扩大 allowed_files。
- 三个小程序页面任务：如果实际页面目录不同，应先修订草案。
- `miniprogram/app.json`：后续可拆成独立路由任务，避免多个前端任务同时修改。

当前不建议把 `database-items-schema-doc-001` 扩展为真实数据库迁移任务。真实写库必须另起高风险任务。

## 6. docs missing warning 的处理建议

Shadow onboarding 发现：

`D:/code/road_to_boss/docs missing`

处理建议是下一轮只批准执行：

`docs-mvp-constraints-001`

该任务允许创建 `docs/MVP_CONSTRAINTS.md`，但仍必须经过用户明确审批后才能写入业务仓库。本轮不创建业务仓库 docs 目录，不创建业务仓库文档。
