# 吉鱼局 docs-mvp-constraints-001 执行报告

## 执行结论

V1.4.3 受控执行第一步已完成。本轮只执行 `docs-mvp-constraints-001`，只在业务仓库创建并写入：

`D:/code/road_to_boss/docs/MVP_CONSTRAINTS.md`

执行前确认 `D:/code/road_to_boss/docs` 不存在，因此本轮额外创建了 `docs/` 目录。这符合本任务的 allowed_files 边界和上一轮 shadow onboarding 的 `docs missing` warning 处理建议。

## 已写入内容

`MVP_CONSTRAINTS.md` 已明确：

- 吉鱼局第一版只做吉林大学前卫南区闲置信息撮合。
- 第一版允许发布、浏览、详情查看、复制联系方式、本人下架和基础人工审核预留。
- 第一版禁止支付、平台担保、平台代收款、租赁履约、押金、平台回收、平台定价、报价、验货、入库、退款、仲裁、配送、站内聊天、信用分、自动风控裁决和金融相关功能。
- `seller_openid` 只能由后端根据云函数上下文写入，前端不能覆盖，列表和详情接口不能返回。
- `.env`、`.env.*`、secret、token、`project.private.config.json` 和真实凭据不能读取或暴露。
- allowed_files 外编辑默认禁止。
- 数据库写入、迁移、删除数据、merge、生产提交、飞书总表写入必须单独审批。
- 真实业务执行必须保留 checkpoint、audit、executor_result 和 changed_files。
- 长期 DeepSeek Pro 只能作为控制层研究员和评估输入源，不能直接修改业务代码、生成可执行 task_plan、调用 executor 或审批。
- 长期 Pro 输出必须经过 `artifact -> Codex evaluation -> backlog proposal -> user approval -> task_plan`。

## 未执行事项

本轮没有执行完整 MVP task_plan，也没有执行后续任务：

- 未修改 `miniprogram/`
- 未修改 `cloudfunctions/`
- 未修改 `database/`
- 未修改 `project.config.json`
- 未修改 `package.json`
- 未创建 `items` 云函数
- 未创建发布页、列表页、详情页
- 未触发数据库写入、迁移、删除数据
- 未触发 merge
- 未调用长期 Pro 执行任务

## changed_files

唯一业务文件变化：

- `docs/MVP_CONSTRAINTS.md`

`docs/` 目录为本轮允许创建的父目录。

## 下一步

请重新运行 shadow onboarding，确认：

- `docs` 目录 warning 消失。
- 业务代码目录仍未被修改。
- secret / token / openid 未被触碰。
- 长期 Pro 未越界。

重新通过后，再进入路径确认任务，而不是直接执行云函数或页面开发。
