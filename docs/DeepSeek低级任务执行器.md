# DeepSeek 分层执行器

## 定位

DeepSeek 在当前架构里分两层：

- `deepseek_pro_1/2/3`：中坚任务池，默认模型 `deepseek-v4-pro`。
- `deepseek_flash`：最简单任务，默认模型 `deepseek-v4-flash`。

Codex 仍然负责最高级任务：

- 关键节点审查。
- 复杂代码执行。
- merge 前判断。
- 高风险任务复核。

`deepseek_low` 作为旧兼容别名保留，等价于 flash 层。

适合：

- 文档草稿。
- 需求摘要。
- 检查清单。
- QA 初稿。
- 低风险分析。
- 简单报告。
- 中等复杂度分析草稿，使用 pro 池。

不适合：

- 直接改核心代码。
- 数据库写入。
- merge。
- 生产环境操作。
- 支付、权限、删除数据等高风险决策。

## 配置

PowerShell：

```powershell
$env:DEEPSEEK_API_KEY="你的 key"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_PRO_MODEL="deepseek-v4-pro"
$env:DEEPSEEK_FLASH_MODEL="deepseek-v4-flash"
```

可选：

```powershell
$env:DEEPSEEK_MAX_TOKENS="1600"
$env:DEEPSEEK_TEMPERATURE="0.2"
$env:DEEPSEEK_TIMEOUT_SEC="120"
```

## 执行器策略

Project Profile 里配置：

```json
{
  "high_executor": "codex_exec",
  "approval_reviewer_executor": "codex_exec",
  "mid_executor_1": "deepseek_pro_1",
  "mid_executor_2": "deepseek_pro_2",
  "mid_executor_3": "deepseek_pro_3",
  "simple_executor": "deepseek_flash"
}
```

Task Template 里使用：

```json
{
  "executor": "low_cost_executor",
  "allowed_file_patterns": [
    "runs/{request_id}/deepseek_review.md"
  ],
  "inputs": {
    "output_path": "runs/{request_id}/deepseek_review.md"
  }
}
```

中坚任务模板使用：

```json
{
  "executor": "mid_executor_1",
  "allowed_file_patterns": [
    "runs/{request_id}/product_analysis.md"
  ],
  "inputs": {
    "output_path": "runs/{request_id}/product_analysis.md"
  }
}
```

关键审查模板使用：

```json
{
  "executor": "approval_reviewer_executor",
  "needs_approval": true
}
```

## 示例

生成 Flash 简单任务计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\low_level_review.json `
  --request-id jiyuju-report-review-001 `
  --requirement "生成举报商品审查草稿" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-review-001\task_plan.json
```

执行任务计划：

```powershell
python -m orchestrator.runner --plan runs\jiyuju-report-review-001\task_plan.json
```

输出文件：

```text
runs/jiyuju-report-review-001/deepseek_review.md
```

生成 Pro 中坚任务池计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\mid_level_analysis.json `
  --request-id jiyuju-report-mid-001 `
  --requirement "分析举报商品功能" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-mid-001\task_plan.json
```

生成 Codex 关键节点审查计划：

```powershell
python -m orchestrator.runner `
  --project-profile projects\jiyuju\project_profile.json `
  --template projects\jiyuju\task_templates\critical_codex_review.json `
  --request-id jiyuju-report-critical-001 `
  --requirement "关键节点审批" `
  --var feature=report `
  --var feature_name=举报商品 `
  --write-plan-only `
  --output runs\jiyuju-report-critical-001\task_plan.json
```

## 安全边界

- 没有 `DEEPSEEK_API_KEY` 时，执行器返回 `blocked`。
- 模型输出会写入 `inputs.output_path`。
- 输出文件必须在 `allowed_files` 里，否则会被结果治理层拦截。
- DeepSeek 输出默认 `needs_human_review=true`。
- DeepSeek 任务默认附带 `llm_generated_content_requires_review` 风险。
