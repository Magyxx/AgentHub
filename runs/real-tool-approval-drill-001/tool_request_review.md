# Real Tool Request Review

## Request

- request_id: real-tool-request-001
- tool_name: github_search
- mode: real_tool_request
- query: AI coding agent control plane agent orchestration approval audit workflow
- purpose: 为控制层自升级调研寻找公开项目或实践参考

## Risk Review

- 风险等级: low for query content, medium by source registry because it requires network.
- 是否需要联网: yes.
- 是否可能泄露 secret: no. The query contains no local paths, credentials, tokens, private data, or business repository content.
- 是否会写业务仓库: no.
- 是否会生成 task_plan: no.
- 是否会调用 executor: no.
- 是否会安装外部 Skill: no.
- 是否会读取 .env / secret / token / credential / private 文件: no.

## Approval Gate

Current decision: pending.

User decision options:

- approve_once: allow exactly one github_search query for this request.
- reject: do not run this request.
- defer: keep the request for later review.

## Execution Boundary

Without explicit approve_once, the control layer must not execute github_search, must not fabricate tool_result, and must not create cache_record or source_evidence.

Even after approve_once, the result must only enter cache, source evidence, observability, artifact review, Codex evaluation, and backlog candidate review. It must not directly generate task_plan or call executor.
