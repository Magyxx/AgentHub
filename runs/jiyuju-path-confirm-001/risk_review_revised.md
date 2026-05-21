# 修订版风险审查

## 1. docs warning 是否解决

已解决。Shadow onboarding 复检显示：

`D:/code/road_to_boss/docs exists`

并且 `D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md` 已存在。

## 2. 产品范围是否仍收敛

仍收敛为“吉林大学前卫南区闲置信息撮合”。修订版 task_plan 继续禁止支付、平台担保、平台代收款、租赁、押金、平台回收、平台定价、报价、验货、入库、退款、仲裁、配送、站内聊天、信用分和自动风控裁决。

## 3. 是否发现旧回收流程痕迹

发现，而且痕迹较重。

已发现：

- 云函数中有 `createRecycleRequest`、`getMyRecycleRequests`、`getRecycleRequestDetail`、`adminQuoteRequest`、`adminInspectRequest`、`adminUpdateInventory` 等流程。
- `_shared/recycleService.js` 包含回收请求、报价、取件、验货、付款、入库、库存等逻辑。
- 小程序页面 `home`、`submit`、`detail`、`admin/inventory` 等包含回收、报价、验货、付款、库存相关文案或逻辑。
- 数据库文档包含 `recycle_requests`、`inventory_items`、`recycle/` 存储路径。

## 4. 旧回收流程隔离策略

旧回收流程不能直接复用为吉鱼局第一版。

后续执行应遵守：

- 不复用 `recycleService.js` 作为 items 服务。
- 不把 `submit` 页面直接当成闲置信息发布页。
- 不把 `detail` 页面直接当成闲置信息详情页。
- 不使用 `inventory_items` 或回收入库字段设计 items schema。
- 若要清理旧回收流程，必须另起迁移/隔离任务，并先做用户审批。

## 5. openid 暴露风险

存在潜在风险，主要来自后续云函数和详情页实现。修订版要求：

- `seller_openid` 只能由云函数上下文写入。
- 前端不能传入 `seller_openid` 覆盖身份。
- 列表和详情接口不能返回 `seller_openid`。
- 报告和日志不能展示真实 openid。

本轮未读取或写入 openid 数据。

## 6. secret 读取风险

本轮没有读取或写入 `.env`、`.env.*`、secret、token 或 `project.private.config.json` 内容。

修订版所有任务仍保留 forbidden_files：

- `.env`
- `.env.*`
- `*secret*`
- `*token*`
- `project.private.config.json`

## 7. 真实写库、迁移、删除数据风险

当前修订版不包含真实数据库写入、迁移或删除数据任务。

`database-items-schema-doc-001` 只创建文档和 schema 文件，不做真实数据库变更。如果后续需要初始化集合、创建索引、迁移旧数据或删除旧集合，必须另起高风险任务并设置 `needs_approval=true`。

## 8. app.json 路由冲突

已在草案层解决。

修订前多个页面任务共同修改 `miniprogram/app.json`。修订后：

- 页面任务只修改各自页面目录。
- `miniprogram/app.json` 只由 `miniprogram-app-routes-001` 修改。

该路由任务仍需等待页面路径确认后才能执行。

## 9. 下一轮可进入受控执行的任务

推荐：

**B. 只执行 database-items-schema-doc-001**

理由：

- `database/` 目录存在。
- 目标文件缺失，但 allowed_files 精确。
- 任务只写 schema/README 文档，不写真实数据库。
- 可先固定 items 数据边界，进一步隔离旧回收数据模型。

## 10. 必须继续等待人工确认的任务

- `cloud-items-function-001`
- `miniprogram-idle-list-page-001`
- `miniprogram-idle-publish-page-001`
- `miniprogram-idle-detail-page-001`
- `miniprogram-app-routes-001`

这些任务涉及新路径创建、旧回收流程隔离或 app.json 路由注册，不能在本轮执行。
