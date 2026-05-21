# V1.6.12 Adoption Fit Scorecard

评分维度每项 0-5 分。`coupling_impact` 分数越高，表示越低耦合、越容易安全接入。总分满分 35。

| 排名 | candidate | control_layer_alignment | implementation_simplicity | risk_control | evidence_strength | immediate_utility | long_term_value | coupling_impact | total | recommendation |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Daily research source evidence quality gate | 5 | 4 | 5 | 4 | 4 | 5 | 5 | 32 | accept_to_backlog |
| 2 | Agent session audit 标准化 | 5 | 4 | 4 | 3 | 5 | 5 | 4 | 30 | accept_to_backlog |
| 3 | Project-level tool / MCP allowlist registry | 5 | 3 | 3 | 3 | 4 | 5 | 3 | 26 | accept_to_backlog |
| 4 | Agent activity workbench card | 4 | 3 | 4 | 3 | 3 | 4 | 3 | 24 | defer |
| 5 | Governance policy views | 4 | 3 | 4 | 3 | 2 | 4 | 3 | 23 | defer |

## 评分解释

### Daily research source evidence quality gate

这个候选得分最高，因为它直接解决 V1.6.12 暴露出来的核心问题：真实联网结果虽然有用，但不能直接当作实现依据。它和现有 `daily_research`、`source_deduper`、`tool_result_cache`、`tool_observability`、`artifact_review` 都高度兼容，可以先以 schema/dry-run 方式落地，低耦合且价值高。

### Agent session audit 标准化

这个候选几乎同样重要。控制层已经有 task intake、dispatcher、tool request、artifact、evaluation、ledger、snapshot 等多条线，如果没有统一 audit 字段，后续会难以回溯。它可以低风险从文档和 schema 做起。

### Project-level tool / MCP allowlist registry

这个候选长期价值很高，尤其是在 GitHub tool source split 后，不同项目需要不同工具边界。但它触及 permission 和 tool governance，风险比前两个高，因此需要更强红队测试和分阶段落地。

### Agent activity workbench card

这个候选能改善体验，但依赖底层 audit 标准化。如果先做 UI，容易出现状态不准或功能膨胀。因此建议 defer，等审计和证据闸门稳定后再做。

### Governance policy views

这个候选能降低治理理解成本，但当前已有 runbook、tool matrix、evolution ledger 等文档。短期继续加视图可能增加复杂度，建议等 bytedance_comp 进入正式开发节奏后再看。
