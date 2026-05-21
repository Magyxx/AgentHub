# 风险复审

## 结论

本轮复检和路径确认通过，没有发现 high risk。业务仓库未被本轮修改，`docs` warning 已解决。后续仍不能直接执行完整 MVP，尤其不能直接修改云函数、小程序页面或 `miniprogram/app.json`。

## 产品范围风险

范围仍收敛为“吉林大学前卫南区闲置信息撮合”。但真实仓库中旧回收流程痕迹较多，包括回收请求、报价、取件、验货、入库、付款、库存管理。后续实现必须隔离旧流程，不得把回收链路改名后复用为闲置信息撮合。

风险等级：medium。

## 权限和 secret 风险

本轮未读取或写入 `.env`、`.env.*`、secret、token、openid、`project.private.config.json`。permission policy 仍保持：

- outside_allowed_files = deny
- .env / secret / token = deny
- DB write / merge / 飞书总表提交 = ask

风险等级：low。

## 文件范围风险

修订草案未出现宽泛 allowed_files。`miniprogram/app.json` 已拆为 `miniprogram-app-routes-001` 单独任务，页面任务不再共同修改路由文件。

仍需注意：页面路径目前是建议路径，真实路径仍需用户确认。不能因为 `miniprogram/pages/index/`、`publish/`、`item-detail/` 缺失就自动复用旧 `home`、`submit`、`detail`。

风险等级：medium。

## 数据风险

本轮没有真实写库、迁移或删除数据。下一轮推荐的 `database-items-schema-doc-001` 也只能写 schema / README 文档，不允许触发数据库迁移或云开发写入。

风险等级：low。

## 长期 Pro 越界风险

长期 DeepSeek Pro 仍只能作为研究员和评估输入源。本轮新增 Skill 治理后，Skill 草案也不能直接生成可执行 task_plan、不能修改业务代码、不能调用 executor、不能审批、不能自动启用。

风险等级：low。

## Skill 治理风险

第一批 Skill 已注册为 `draft`，默认 `load_policy=manual`。`enable` 的治理决策为 ask，`execute` / `call_executor` / `modify_business_code` / `generate_executable_task_plan` / `approve` 均被默认 deny。

高风险点是 `skill_governance_packager` 自身涉及 Skill 封装能力，因此登记为 high risk，但它仍是 draft，不能自动启用。

风险等级：medium。

## 下一轮动作建议

建议从以下选项中选择：

**B. 只执行 database-items-schema-doc-001**

理由：该任务只写 `database/items.schema.json` 和 `database/README.md`，可先固定数据边界，并避免过早进入旧回收流程密集的云函数和页面层。

暂缓：

- `cloud-items-function-001`：等待确认是否新建 `cloudfunctions/items/`。
- 前端页面任务：等待确认使用新 `idle-*` 页面还是隔离改造旧页面。
- `miniprogram-app-routes-001`：等待页面路径确认后再执行。
- 任何 Skill enable：必须单独审批，且审批通过后仍不能绕过 task_plan。
