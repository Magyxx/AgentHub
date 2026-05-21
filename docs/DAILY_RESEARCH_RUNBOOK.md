# Daily Research Runbook

## 1. Purpose

`daily_research` is the control-layer path for recurring research artifacts. It is allowed to collect or request research inputs, create artifacts, run Codex evaluation, and create backlog candidates.

It is not allowed to modify code, call executors, generate executable task plans, or bypass user approval.

## 2. Jobs

Current jobs:

```text
architecture_self_upgrade_daily
ai_breakthrough_daily
```

`architecture_self_upgrade_daily` is for control-layer self-upgrade research.

`ai_breakthrough_daily` is for AI learning material and should default to learning archive or deferred review unless the user explicitly promotes an item through the normal approval chain.

## 3. Modes

### dry_run

Use this mode to verify the pipeline without real network access.

Required labels:

```text
mode=dry_run
evidence_level=low
requires_real_tool_run=true
```

Dry-run output cannot be treated as real research.

### real_tool_request

Use this mode to generate a real-network tool request for user approval.

This mode does not execute network access. It creates a request that can be reviewed in the tool request inbox or a run-specific approval report.

### real_tool_with_recurring_approval

Use this mode only after the user separately approves a recurring policy.

Even with recurring approval:

1. Daily queries must stay within the approved purpose.
2. Query count and result count limits must be enforced.
3. Results must go through source evidence, Codex evaluation, and backlog candidate review.
4. Candidates still require user review before proposal or task planning.

## 4. Default For Architecture Self-Upgrade

For `architecture_self_upgrade_daily`, the recommended default is:

```text
mode=real_tool_request
tool=web_search
max_queries_per_day=1
max_results_per_query=10
```

Default query theme:

```text
AI coding agent control plane / agent workflow governance / approval / audit / checkpoint / tool permission / registry
```

This default does not enable automatic real-network execution.

## 5. Required Outputs

Every daily research run must produce:

```text
artifact.json
artifact.md
codex_evaluation.json
backlog_candidate.json
audit.jsonl
```

Real-tool runs must also produce:

```text
tool_result.json
tool_result_summary.md
source_evidence.json
cache_record.json
observability_record.json
```

## 6. Review Chain

The only allowed chain is:

```text
research_artifact
  -> codex_evaluation
  -> architecture_backlog
  -> user_review
  -> backlog_proposal
  -> user_approval
  -> draft_task_plan
  -> executable_task_plan
```

The following paths are forbidden:

```text
research_artifact -> executable_task_plan
backlog_candidate -> executable_task_plan
daily_research -> executor
Skill -> executor
```

## 7. Safety Rules

Regardless of mode, daily research must not:

1. Automatically modify code.
2. Automatically generate executable task plans.
3. Automatically enter proposal.
4. Automatically call executors.
5. Automatically enable tools, Skills, or executors.
6. Treat dry-run output as real research.
7. Treat product pages, community posts, or search snippets as high-confidence implementation evidence without human review.
