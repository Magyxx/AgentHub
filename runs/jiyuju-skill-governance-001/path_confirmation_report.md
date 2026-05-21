# 吉鱼局路径确认报告

## 结论

本轮只读路径确认完成。Shadow onboarding 复检已通过，`docs` warning 已消失，`D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md` 已存在。

真实业务仓库当前仍明显保留旧回收流程结构：云函数、页面、数据库文档中存在回收、报价、取件、验货、入库、付款、库存等痕迹。因此后续不能直接写云函数或页面，也不能直接复用现有 `home`、`submit`、`detail` 页面作为闲置信息撮合页面。

## Shadow Onboarding 复检

- 复检状态：passed
- `D:/code/road_to_boss/docs`：exists
- `D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md`：exists
- high risk：无
- 长期 Pro：未注册成业务产品角色，仍不能执行、审批或改代码
- permission policy：仍保持 outside_allowed_files=deny，.env / secret / token=deny，DB write / merge / 飞书总表提交=ask

## 路径确认

| 路径 | 状态 | 处理建议 |
|---|---|---|
| `cloudfunctions/` | exists | 云函数根目录存在 |
| `cloudfunctions/items/` | missing | 可作为新 items 云函数候选路径，但必须先用户确认 |
| `cloudfunctions/items/index.js` | missing | 候选主入口，当前不得创建 |
| `cloudfunctions/items/package.json` | missing | 候选依赖文件，当前不得创建 |
| `miniprogram/` | exists | 小程序根目录存在 |
| `miniprogram/app.json` | exists | 使用 app.json 管理路由，必须拆成独立任务 |
| `miniprogram/pages/` | exists | 页面根目录存在 |
| `miniprogram/pages/index/` | missing | 原草案路径不存在；现有首页是 `pages/home/` |
| `miniprogram/pages/publish/` | missing | 原草案路径不存在；现有类似页面是 `pages/submit/` |
| `miniprogram/pages/item-detail/` | missing | 原草案路径不存在；现有类似页面是 `pages/detail/` |
| `database/` | exists | 数据库文档目录存在，但现有文档偏回收流程 |
| `database/items.schema.json` | missing | 可作为下一轮低风险 schema 文档候选 |
| `database/README.md` | missing | 可作为下一轮低风险 database 总说明候选 |

## 真实结构摘要

云函数目录当前包含：

`adminCompleteRequest`、`adminInspectRequest`、`adminListRecycleRequests`、`adminMarkPaid`、`adminMarkPickedUp`、`adminQuoteRequest`、`adminRejectRequest`、`adminSchedulePickup`、`adminUpdateInventory`、`cancelRecycleRequest`、`createRecycleRequest`、`getAdminStats`、`getMyRecycleRequests`、`getRecycleRequestDetail`、`login`、`respondFinalPrice`、`respondQuote`、`_shared`、`package.json`。

小程序页面当前包含：

`admin`、`detail`、`home`、`my`、`profile`、`rules`、`submit`。

`app.json` 当前注册：

`pages/home/index`、`pages/submit/index`、`pages/my/index`、`pages/detail/index`、`pages/rules/index`、`pages/profile/index`、`pages/admin/index/index`、`pages/admin/requests/index`、`pages/admin/request-detail/index`、`pages/admin/inventory/index`。

数据库目录当前包含：

`init_collections.md`、`security_rules.md`、`seed_data.md`、`storage.md`。

## 旧回收流程痕迹

已发现旧回收流程痕迹，包含：

- 回收请求云函数：`createRecycleRequest`、`getMyRecycleRequests`、`getRecycleRequestDetail`、`cancelRecycleRequest`
- 管理端流程：报价、验货、取件、付款、入库、库存管理
- 共享服务：`cloudfunctions/_shared/recycleService.js`
- 页面：`home`、`submit`、`detail`、`admin/inventory`
- 数据库文档：`recycle_requests`、`inventory_items`、`storage.md` 中的 `recycle/` 路径

处理原则：

这些内容只能作为需要隔离的旧流程记录，不能直接复用为吉鱼局第一版的闲置信息撮合功能。后续任务应创建或改造明确的闲置信息模块，并持续检查禁止关键词。

## Skill 治理确认

第一批本地控制层 Skill 已登记为 `draft`，默认不可执行、不可调用 executor、不可修改代码、不可审批、不可自动启用。`jiyuju_path_confirmation` 仅允许作为吉鱼局只读路径确认草案，启用前仍需用户审批。

## 下一步建议

推荐下一轮动作：

**B. 只执行 database-items-schema-doc-001**

理由：该任务只创建 `database/items.schema.json` 和 `database/README.md`，风险低，可先把“信息撮合”的数据边界固定下来。云函数和前端页面均需继续等待路径确认或用户确认。
