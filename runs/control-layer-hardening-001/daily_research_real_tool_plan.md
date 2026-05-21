# Daily Research Real Tool Plan

## Current dry_run proves

- job scheduling shape
- artifact/evaluation/backlog candidate file emission
- audit logging
- dry-run evidence labeling

## Current dry_run cannot prove

- real source retrieval
- source freshness
- citation quality
- community signal reliability

## Tool plan

| tool | risk_level | permission_policy |
| --- | --- | --- |
| GitHub search | medium | ask before real network use; write only artifact |
| web search | medium | ask before real network use; cite sources |
| arXiv search | low | allow for read-only paper metadata when available |
| HN / community search | medium | ask before external community retrieval |

Tool results must enter artifact.json and artifact.md as facts with source fields.
Failures must be recorded in audit.jsonl and evidence_gaps.
The model must set requires_real_tool_run=true unless a real tool result is present.
User approval remains required before adopting any high-risk architecture change.