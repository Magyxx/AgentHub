# 吉鱼局 MVP task_plan 草案评审

## 1. 草案目标

本草案用于把已通过 Shadow Onboarding Gate 的吉鱼局项目，从“可接入”推进到“可审核的第一份 MVP 执行计划”。当前 `next_allowed_action` 是 `generate_draft_task_plan_only`，所以本轮只生成计划草案和评估报告，不执行任务，不触发 executor，不修改 `D:/code/road_to_boss`。

MVP 目标被明确收敛为：吉林大学前卫南区闲置信息撮合。第一版只做发布、浏览、详情、联系方式复制、本人下架和基础人工审核预留，不做支付、担保、租赁、平台回收、退款、仲裁、配送、站内聊天、信用分或自动风控裁决。

## 2. 为什么现在只生成草案

Shadow onboarding 的状态是 `passed`，但下一步只允许 `generate_draft_task_plan_only`。这说明控制层已经认可项目可以进入下一阶段设计，但还没有用户批准任何业务仓库写入。

因此，本轮不能创建 `D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md`，也不能改 `miniprogram`、`cloudfunctions` 或 `database`。所有业务改动都必须等用户审核本草案后，再进入受控执行。

## 3. 任务说明

| task_id | 作用 | 执行边界 |
|---|---|---|
| docs-mvp-constraints-001 | 创建业务仓库 MVP 约束文档，把第一版范围、禁止事项、长期 Pro 边界写入业务仓库 | 下一轮建议优先执行；只允许 `docs/MVP_CONSTRAINTS.md` |
| cloud-items-function-001 | 设计 `items` 云函数，支持发布、列表、详情、本人下架 | 需要人工确认云函数路径；不允许扩大到 `cloudfunctions/**` |
| database-items-schema-doc-001 | 补充 `items` 集合 schema / README 说明 | 只写文档和 schema，不做真实数据库迁移 |
| miniprogram-publish-page-001 | 实现闲置信息发布页 | 需要人工确认页面目录和 `app.json` 路由 |
| miniprogram-list-page-001 | 实现首页闲置信息列表 | 需要人工确认首页现有结构 |
| miniprogram-detail-page-001 | 实现详情页、复制联系方式、本人下架入口 | 需要人工确认详情页目录命名 |
| qa-mvp-boundary-review-001 | 检查禁止关键词、隐私泄露和下架权限 | 只输出 `runs/jiyuju-mvp-001/review_report.json` |
| manual-acceptance-checklist-001 | 生成微信开发者工具人工验收清单 | 只输出 `runs/jiyuju-mvp-001/manual_acceptance_checklist.md` |

## 4. Checklist 符合性

本草案符合 Project Onboarding Checklist 的核心要求：

- `project_profile`：使用 `project_id=jiyuju`，`repo_path=D:/code/road_to_boss`，项目类型为微信小程序云开发。
- `constraints`：所有任务都围绕前卫南区闲置信息撮合，不继续推进平台回收。
- `permission_policy`：任务均声明 forbidden files，禁止 `.env`、secret、token、真实凭据。
- `task_templates`：沿用当前 task_plan 结构，包含 task_id、executor、dependencies、allowed_files、forbidden_files、inputs、success_criteria。
- `allowed_files`：每个任务使用精确文件路径，没有 `miniprogram/**`、`cloudfunctions/**`、`database/**` 这类宽泛路径。
- `checkpoint/audit/approval`：本草案本身为 draft_only；进入执行前仍需要用户审批。
- `registry`：任务仅引用当前已知 executor 名称：`aider_patch`、`codex_exec`、`script`。

## 5. 路径确认点

确定路径：

- `docs/MVP_CONSTRAINTS.md`：由 shadow onboarding 的 `docs missing` warning 直接导出，适合作为第一步受控执行。
- `database/items.schema.json`、`database/README.md`：当前 shadow onboarding 已确认 `database` 目录存在，但具体文件是否已有需要执行前检查。

需要用户确认或执行前探测的路径：

- `cloudfunctions/items/index.js`
- `cloudfunctions/items/package.json`
- `miniprogram/pages/publish/*`
- `miniprogram/pages/index/*`
- `miniprogram/pages/item-detail/*`
- `miniprogram/app.json`

如果实际仓库的云函数或页面组织方式不同，必须回到草案修订，不得把 allowed_files 放宽成整个目录。

## 6. allowed_files 宽度评估

当前草案没有宽泛 allowed_files。所有业务改动任务都限制在具体文件。`miniprogram/app.json` 会被发布页、列表页、详情页三个任务共同触碰，存在路由冲突风险；执行时应串行处理这些前端任务，或先拆出单独的 `app-json-routes-001` 路由任务。

## 7. 高风险任务评估

本草案不包含真实写库、数据库迁移、生产提交、merge、删除数据或生产工具调用任务，因此没有标记 `needs_approval=true` 的高风险任务。

但以下任务在进入执行前需要人工确认路径：

- `cloud-items-function-001`
- `miniprogram-publish-page-001`
- `miniprogram-list-page-001`
- `miniprogram-detail-page-001`

一旦后续任务加入真实 DB 写入、迁移、merge、生产提交或删除数据，必须单独拆分为高风险任务并设置 `needs_approval=true`。

## 8. 下一阶段建议

建议进入下一阶段，但只批准执行：

`docs-mvp-constraints-001`

理由：它是低风险、单文件、直接回应 `docs missing` warning 的任务，可以先把 MVP 边界写进业务仓库。完成后应重新运行 shadow onboarding，确认 warning 消失，再决定是否推进云函数或先做路径人工确认。
