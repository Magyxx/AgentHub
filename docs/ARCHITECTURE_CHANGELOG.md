# Architecture Changelog

## RC-1

- 建立项目接入门禁。
- 建立 maturity gate。
- jiyuju 和 bytedance_comp 均通过 shadow onboarding。

## RC-2

- 建立 Level 1 review-only Skill 状态。
- 完成权限红队测试。
- 完成 checkpoint / audit replay。
- 明确 Skill 不允许 business execution、call executor、approve 或生成 executable task_plan。

## RC-3

- 建立 task acquisition pipeline。
- 支持 user_request、approved_task_plan、approved_proposal、daily_research、workbench_action、retry 六类来源。
- 支持 task envelope、queue、claim、retry、checkpoint 和 audit。
- 验证 artifact / candidate 不能绕过 proposal / approval 直接进入 executable task_plan。

## RC-4

- 建立真实工具接入前置层。
- 支持 tool source registry、tool result cache、source dedup、source evidence、tool observability。
- dry_run、fixture、real_tool_request、real_tool 边界明确。
- 真实联网默认仍需用户审批。

## RC-4.1

- 建立 connector auth health gate。
- `401 token_expired` 不会导致自动重试、自动换工具或伪造结果。
- GitHub connector 健康状态必须单独验证，不能凭外部连接状态推断本地工具健康。

## RC-4.2

- 废弃语义模糊的 `github_search`。
- 拆分为 `github_repo_read`、`github_public_search`、`github_pr_review`、`github_action_codex`。
- `github_public_search` 的 expired 状态不污染 `github_repo_read`。
- `github_repo_read` 仍停在 request gate，需要用户补充 repo/path 并单独审批。

## RC-5 Candidate

- V1.6.12 完成一次真实 `web_search` 自升级试跑。
- 已生成 tool result、source evidence、cache、observability、research artifact、Codex evaluation 和 backlog candidate。
- V1.6.13-b 补齐人类可读评估文档和用户审核队列。
- V1.6.13-c 补齐 source deep dive、candidate deep review、adoption fit scorecard、learning guide 和 review decision guide。
- V1.6.14 完成用户审核决策落账。

用户已接受进入 backlog：

- Agent session audit 标准化
- Project-level tool / MCP allowlist registry
- Daily research source evidence quality gate

用户已暂缓：

- Agent activity workbench card
- Governance policy views

RC-5 仍为 candidate。原因是以上候选尚未生成 proposal、task_plan、implementation 或 release。进入 backlog 不等于已实现。

## 上传前规则

控制层 checkpoint 上传前必须遵守：

- 先更新落档文档和 release snapshot。
- 再执行 git status / branch / remote / sensitive scan / business repo isolation check。
- 再执行所有测试。
- 测试通过后才允许创建 checkpoint 分支。
- 测试通过后才允许 `git add` 指定安全文件。
- staged 检查通过后才允许 commit。
- commit 后才允许 push checkpoint 分支。

禁止：

- 测试前 git add / commit / push
- push main
- tag
- GitHub release
- 提交 secret、token、credential、private 文件
- 修改 bytedance_comp 或 road_to_boss 业务仓库
