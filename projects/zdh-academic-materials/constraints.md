# 学术材料管理系统 zdh 项目约束

## 项目定位

这是 `D:/code/zdh` 下的既有学术材料管理系统。当前多智能体架构只作为控制层和任务编排层接入，不复制、不搬迁、不覆盖原项目源码和真实材料。

## 目录边界

- 核心应用：`academic_management/`
- 项目文档：`docs/`
- 回归脚本：`tools/`
- 运行产物：`runtime/`
- 上传材料：`uploads/`
- 填充结果：`filled_documents/`
- Agent 安全输出：`agent_runs/`

## 严禁默认修改

- `.env`
- `academic_management/.env`
- `academic_management/.venv/**`
- `academic_management/instance/**`
- `academic_management/generated_outputs/**`
- `academic_management/runtime/**`
- `runtime/**`
- `uploads/**`
- `filled_documents/**`
- 原始 `.pdf`、`.docx`、`.xlsx` 材料

允许 Agent 写入：

- `agent_runs/<request_id>/**`

## 审批要求

以下动作必须审批：

- 删除、覆盖、移动真实材料。
- 修改数据库结构或迁移数据。
- 批量导出、批量重命名、批量填充。
- 公网隧道、部署、生产环境相关操作。
- 修改身份、成果、评分、导出规则中的关键逻辑。

## 模型分工

- Codex：关键代码改造、数据库/导出/评分/审批节点审查。
- DeepSeek Pro：中坚分析，如识别流程、事实账本、模板填写、评分逻辑的方案和风险分析。
- DeepSeek Flash：简单摘要、检查清单、文档草稿。
- Script：回归检查、编译检查、关键格检查、dry-run。

## 双开原则

- 当前架构目录 `D:/code/Muti-agent-Architecture` 保持为控制层。
- zdh 项目目录 `D:/code/zdh` 保持为业务项目。
- 双开时使用 `workspaces/multi-agent-plus-zdh.code-workspace`。
- 生成的 task plan 保存在当前控制层 `runs/` 下。
