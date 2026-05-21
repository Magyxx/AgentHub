# Artifact -> Backlog 链路审计

## architecture_self_upgrade_scout-2026-05-20-dry_run

- agent_id: architecture_self_upgrade_scout
- research_artifact_exists: True
- codex_evaluation_exists: True
- backlog_candidate_exists: True
- backlog_status: pending_codex_evaluation
- evaluation_decision: candidate
- proposal_possible_after_review: True
- requires_user_approval: True
- direct_task_plan_blocked: True

## ai_breakthrough_scout-2026-05-20-dry_run

- agent_id: ai_breakthrough_scout
- research_artifact_exists: True
- codex_evaluation_exists: True
- backlog_candidate_exists: True
- backlog_status: deferred
- evaluation_decision: learning_only
- proposal_possible_after_review: False
- requires_user_approval: False
- direct_task_plan_blocked: True

## 规则确认

- artifact 不能直接变成可执行 task_plan。
- learning_only 只能 learning_archive 或 deferred。
- high risk 必须 requires_user_approval=true。