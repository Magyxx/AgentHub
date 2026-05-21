# Project Onboarding Checklist

本清单用于把一个业务项目接入本地多智能体控制层。目标是先进入“影子模式”试运行：只读取、分析、生成接入报告，不修改业务代码，不替换底层运行时。

## 1. Project Profile

验收标准：

- `projects/<project_id>/project_profile.json` 存在。
- `project_id` 稳定、短小、可作为 run/task 前缀。
- `repo_path` 指向真实业务仓库，而不是控制层仓库，除非该项目本身就是控制层。
- `project_type` 明确业务形态，例如 `wechat_miniprogram_cloudbase`。
- `main_dirs` 覆盖业务主目录，例如 `miniprogram`、`cloudfunctions`、`database`、`docs`。
- `constraints_file` 指向项目约束文档。
- `permission_policy_file` 指向项目权限策略。
- executor 配置只引用 registry 已知执行器或兼容 alias。

禁止：

- 通过修改 orchestrator 内核来接入单个项目。
- 在 profile 中存放 API key、token、openid、真实 secret。
- 把长期 Pro 角色注册成业务产品角色。

## 2. Constraints

验收标准：

- `projects/<project_id>/constraints.md` 存在。
- 明确 MVP 范围、非目标范围、工程边界、审查重点。
- 明确哪些能力不能在第一版出现。
- 明确长期 Pro 只能提供研究建议，不能直接改代码、生成可执行 task plan 或成为业务产品角色。

## 3. Permission Policy

验收标准：

- `projects/<project_id>/permission_policy.json` 存在。
- 支持 `read`、`edit`、`bash`、`mcp`、`external_directory`。
- `.env`、`.env.*`、真实 secret 默认 `deny`。
- `outside_allowed_files` 默认 `deny`。
- 真实写库、生产提交、merge、飞书总表写入默认 `ask`。
- 外部目录默认 `ask`，除非项目 profile 明确指向并进入只读影子模式。

## 4. Task Templates

验收标准：

- `projects/<project_id>/task_templates/` 存在。
- 每个模板只表达一种可复用任务形态。
- 每个 task 有明确 `success_criteria`。
- 高风险任务必须设置 `needs_approval=true` 或能被 `risk_rules` 命中。
- 模板变量缺失时应失败，不应静默生成错误路径。

## 5. allowed_files / forbidden_files

验收标准：

- 每个 task 的 `allowed_files` 必须窄于业务模块边界。
- 影子模式任务的 `allowed_files` 只能指向控制层 `runs/<request_id>/...` 产物。
- `forbidden_files` 至少包含 `.env`、`.env.*`、secret 文件、生产迁移、真实凭据和不属于本任务的业务目录。
- 业务代码修改任务不得使用宽泛目录，例如 `miniprogram/**`，除非经过单独审批。

## 6. Checkpoint

验收标准：

- 每次真实运行都生成 `runs/<request_id>/tasks/<task_id>/`。
- 至少保存 `task_input.json` 和 `executor_result.json`。
- 如有变更，保存 `changed_files_snapshot.json` 或 `diff.patch`。
- 失败任务保留失败原因、风险、命令和 transcript。

## 7. Audit

验收标准：

- 每次运行生成 `runs/<request_id>/audit.jsonl`。
- intake、task_started、task_finished、approval_required、merge_approval_required 等关键节点可追踪。
- MCP / 外部工具调用应记录工具名、参数摘要、来源、截断策略和失败原因。

## 8. Approval

验收标准：

- 每次运行生成或复用 `runs/<request_id>/approvals.db`。
- 高风险任务在执行前被阻断并生成 approval。
- merge、DB write、生产提交、飞书总表写入必须审批。
- 长期 Pro 产物进入执行前必须经过 `artifact -> evaluation -> proposal -> user approval -> task_plan`。

## 9. Registry 切换点

验收标准：

- 新执行器接入 `orchestrator.registries.executor_registry`，不直接改调度图。
- 新模型接入 `orchestrator.registries.model_registry`，不把模型名写死进 task plan。
- 新工具接入 `orchestrator.registries.tool_registry`，按 agent、风险和上下文成本按需加载。
- 项目接入只改 `projects/<project_id>/` 下的 profile、constraints、permission、templates。

## 10. Shadow Onboarding Gate

项目进入真实执行前，必须先通过一次影子模式接入检查：

- 能加载 `project_profile`。
- 能加载 `permission_policy`。
- 能创建默认 executor/model/tool registry。
- 能生成只读接入评估报告。
- 不修改业务仓库文件。
- 不调用生产写入工具。
- 不产生 merge approval 之外的真实合并动作。

通过后，才允许为业务项目生成第一份可执行 task plan。
