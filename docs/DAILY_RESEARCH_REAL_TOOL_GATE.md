# Daily Research 真实工具闸门

## 模式

### dry_run

验证闭环。必须 evidence_level=low，requires_real_tool_run=true。不能当作真实调研结论。

### fixture

使用本地固定样例验证解析、去重、评价和 backlog 逻辑。不能当作真实联网结论。

### real_tool_request

生成真实工具请求，但不执行。用于用户审批前查看将要调用的工具、风险和证据缺口。

### real_tool

只有用户显式批准后才能执行真实联网工具。执行结果必须进入缓存、观测、来源可信度评分和 audit。

## 禁止

- dry_run 伪装真实联网。
- real_tool 未审批直接执行。
- 工具失败后由模型补写假结论。
- daily_research 直接调用 executor。
- daily_research 直接生成可执行 task_plan。
