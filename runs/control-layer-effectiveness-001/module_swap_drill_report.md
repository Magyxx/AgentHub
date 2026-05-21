# 模块低耦合替换演练报告

结论：passed。

- mock executor 可以注册，不改 graph: passed
- mock model profile 可以注册，不改 graph: passed
- mock tool 可以注册，并受 permission 拦截: passed
- mock skill 可以进入 registry，但不能自动 enable: passed
- mock project 可以通过 profile 接入: passed
- mock hook 可以通过 HookEngine 接入，不改 graph: passed

未来新增 Claude Code executor、OpenCode executor、新模型、新工具或新 Skill 时，
应走 adapter + registry + permission + hook，而不是重写核心图。