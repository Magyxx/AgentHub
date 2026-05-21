# 吉鱼局 MVP 草案风险评估

## 1. 产品范围风险

主要风险是 road_to_boss 仓库里可能存在“回收流程”相关内容，后续实现如果沿用旧页面、旧文案或旧云函数命名，容易把吉鱼局重新带回平台回收、平台估价、验货入库或交易履约方向。

本草案已经把所有 MVP 任务收敛为“前卫南区闲置信息撮合”，并在云函数、页面和 QA 审查中明确禁止支付、担保、租赁、平台回收、退款、仲裁、配送、站内聊天、信用分和自动风控裁决。

剩余风险：后续执行时如果发现旧代码中已有回收字段或页面，不应直接复用；需要先做路径和语义确认，再决定替换、隔离或删除。

## 2. 权限风险

本草案禁止读取或暴露：

- `.env`
- `.env.*`
- `*secret*`
- `*token*`
- `openid`
- `project.private.config.json`

云函数任务允许从云函数上下文获取当前用户 `openid`，但禁止前端传入 `seller_openid` 覆盖，也禁止详情和列表接口向前端返回 `seller_openid`。

剩余风险：`openid` 是业务身份字段，不应出现在日志、前端渲染、详情接口或人工验收报告中。后续代码审查必须覆盖这一点。

## 3. 文件范围风险

草案没有使用以下宽泛路径：

- `miniprogram/**`
- `cloudfunctions/**`
- `database/**`
- `docs/**`

每个任务都限定到具体文件。当前较明显的文件范围风险是 `miniprogram/app.json` 被三个页面任务共同修改，可能产生路由冲突。执行时应串行运行前端页面任务，或将 `app.json` 路由注册拆成独立任务。

## 4. 数据风险

`database-items-schema-doc-001` 只写 schema / README 文档，不做真实数据库迁移。

当前草案不包含：

- 真实写库任务
- 数据库迁移任务
- 删除数据任务
- 生产提交任务
- merge approval

如果后续新增真实云数据库初始化、索引创建、数据迁移或清理数据，必须拆出高风险任务并设置 `needs_approval=true`。

## 5. 长期 Pro 越界风险

本草案保持长期 DeepSeek Pro 边界：

- 长期 Pro 只能提供研究建议、竞品分析、体验建议或架构评估。
- 长期 Pro 不能成为吉鱼局业务产品角色。
- 长期 Pro 不能直接修改业务代码。
- 长期 Pro 不能直接生成可执行 task_plan。
- 长期 Pro 不能调用 executor。
- 长期 Pro 不能审批。

本草案由 Codex 在 shadow onboarding 后生成，属于 `draft_only`。任何 Pro artifact 仍必须经过 artifact、Codex evaluation、backlog proposal、用户审批，再进入短期 executor 任务。

## 6. 执行风险

应先人工确认路径的任务：

- `cloud-items-function-001`：确认是否应创建 `cloudfunctions/items/`，或现有云函数组织方式是否不同。
- `miniprogram-publish-page-001`：确认发布页目录是否应为 `miniprogram/pages/publish/`。
- `miniprogram-list-page-001`：确认首页目录是否确实为 `miniprogram/pages/index/`。
- `miniprogram-detail-page-001`：确认详情页目录是否应为 `miniprogram/pages/item-detail/`。

下一轮最安全的第一步是只执行 `docs-mvp-constraints-001`。该任务只创建 `docs/MVP_CONSTRAINTS.md`，能解决 shadow onboarding 的 `docs missing` warning，并把业务边界先固定下来。

当前仍不能直接执行完整 MVP。建议顺序是：

1. 用户审核本草案。
2. 只批准 `docs-mvp-constraints-001`。
3. 重新运行 shadow onboarding。
4. 人工确认云函数和页面路径。
5. 再进入后续受控执行。
