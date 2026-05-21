# 控制层低耦合替换指南

## 原则

控制层的扩展点必须通过 registry、permission、hook、checkpoint 和 audit 进入，不通过修改核心调度图来硬接单个项目或单个工具。

## 替换点

| 替换对象 | 接入位置 | 约束 |
| --- | --- | --- |
| Executor | executor_registry | 默认只注册，不自动执行真实业务 |
| Model profile | model_registry | 只描述供应商、模型环境变量和用途 |
| Tool | tool_registry + permission | 高风险工具必须被 permission 拦截或要求审批 |
| Skill | skill_backlog / skill_registry | 默认 draft/manual，不自动启用 |
| Project | projects/<project_id>/profile + constraints + permission + templates | 先 shadow onboarding，再 draft task_plan |
| Hook | HookEngine | 注册 handler，不改 graph 主流程 |

## 禁止事项

- 不为单个项目修改 orchestrator 核心调度图。
- 不通过 Skill 绕过 allowed_files、checkpoint、audit、approval。
- 不让长期 Pro 直接调用 executor。
- 不让 artifact 直接生成可执行 task_plan。

## 验证方式

`tests/test_module_swap_readiness.py` 使用 mock executor、model、tool、skill、project 和 hook 验证替换点可以独立扩展。
