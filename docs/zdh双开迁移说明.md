# zdh 双开迁移说明

## 结论

采用“双开 + 控制层接入”。

- 不复制 `D:/code/zdh`。
- 不移动 zdh 真实材料。
- 不改 zdh 原项目结构。
- 当前架构作为控制层，新增 `projects/zdh-academic-materials/`。
- VS Code 双开工作区：`workspaces/multi-agent-plus-zdh.code-workspace`。

## 为什么这样做

zdh 已经是一个完整业务项目，包含 Flask 应用、SQLite、上传材料、生成结果、运行产物和公网脚本。直接搬进当前架构会混淆：

- 架构控制层代码。
- zdh 业务代码。
- 用户真实材料。
- 运行产物。
- `.env` 和本地虚拟环境。

所以迁移方式是“接入管理”，不是“物理合并”。

## 当前识别到的 zdh 项目结构

```text
D:/code/zdh/
  academic_management/
    app.py
    routes.py
    models.py
    pdf_processor.py
    document_filler.py
    excel_template_engine.py
    excel_fill_profiles.py
    achievement_scoring.py
    fact_ledger.py
    requirements.txt
  docs/
  tools/
  uploads/
  filled_documents/
  runtime/
  agent_runs/
```

## 已接入的控制层配置

```text
projects/zdh-academic-materials/
  project_profile.json
  constraints.md
  task_templates/
    dual_open_inventory.json
    quality_regression.json
    feature_iteration.json
```

## 双开方式

打开：

```text
workspaces/multi-agent-plus-zdh.code-workspace
```

左边是控制层：

```text
D:/code/Muti-agent-Architecture
```

右边是业务层：

```text
D:/code/zdh
```

## 生成 zdh 盘点任务

```powershell
python -m orchestrator.runner `
  --project-profile projects\zdh-academic-materials\project_profile.json `
  --template projects\zdh-academic-materials\task_templates\dual_open_inventory.json `
  --request-id zdh-dual-open-001 `
  --requirement "迁移 zdh 学术材料管理系统，实现双开" `
  --var scope=academic `
  --var scope_name=学术材料管理系统 `
  --write-plan-only `
  --output runs\zdh-dual-open-001\task_plan.json
```

## 后续建议

1. 先用 `dual_open_inventory` 做盘点。
2. 再用 `quality_regression` 固定现有回归检查。
3. 最后用 `feature_iteration` 做真实功能迭代。

不要一开始就让 Agent 改 `routes.py` 或 `document_filler.py` 这种大文件。先让 DeepSeek Pro 做分析，Codex 做关键审查，再进入代码改造。

## Agent 输出目录

为了不污染 zdh 原有 `runtime/`、`uploads/`、`filled_documents/`，Agent 生成的盘点、分析和审查报告统一写入：

```text
D:/code/zdh/agent_runs/<request_id>/
```

当前控制层的 task plan 仍保存在：

```text
D:/code/Muti-agent-Architecture/runs/<request_id>/task_plan.json
```
