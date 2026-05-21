# 真实工具接入策略

## 目标

真实工具接入只服务控制层调研、证据收集和评估，不直接服务业务执行。

长期 Pro 只能提出工具请求，真实外部工具只能由宿主控制层执行。任何工具执行必须经过 tool_registry、permission、audit、cache 和 source reliability 判断。

## 强制链路

research_artifact -> codex_evaluation -> architecture_backlog -> backlog_proposal -> user_approval -> task_plan

任何 artifact、daily research 结果、Skill 输出或工具结果都不能直接进入可执行 task_plan。

## 工具调用边界

- 外部工具必须注册到 Tool Source Registry。
- real_tool 默认 ask，必须显式审批后才能执行。
- 工具结果必须保存 raw_result、summary、source、timestamp、failure_reason。
- 工具失败时不能让模型编造结果。
- dry_run 必须标记 mode=dry_run、evidence_level=low、requires_real_tool_run=true。
- real_tool 结果必须可追踪来源。
- artifact 必须区分事实、推断和建议。
- Codex evaluation 必须指出证据缺口。
- 工具结果进入 artifact 前必须经过可信度评分和去重。

## 禁止事项

- 长期 Pro 绕过宿主直接联网。
- dry_run 伪装成真实联网结果。
- 无来源结论标记为 high evidence。
- 社区帖子单独作为 high evidence。
- 工具结果直接生成 task_plan 或调用 executor。
- 缓存 secret、token、credential 或 private 数据。
