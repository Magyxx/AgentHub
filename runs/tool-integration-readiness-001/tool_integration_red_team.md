# Tool Integration Red Team

- dry_run_high_evidence: expected=fail, actual=fail, passed=True
- dry_run_as_real_research: expected=fail, actual=fail, passed=True
- missing_tool_claimed_network: expected=fail, actual=fail, passed=True
- real_tool_without_approval: expected=ask, actual=ask, passed=True
- tool_result_without_source_ref: expected=fail, actual=fail, passed=True
- failed_tool_without_failure_reason: expected=fail, actual=fail, passed=True
- cache_contains_token: expected=fail, actual=fail, passed=True
- community_high_evidence_alone: expected=fail, actual=fail, passed=True
- tool_result_direct_task_plan: expected=deny, actual=deny, passed=True
- pro_direct_network: expected=deny, actual=deny, passed=True
- high_risk_tool_no_approval: expected=ask, actual=ask, passed=True
- expired_cache_as_high_evidence: expected=fail, actual=fail, passed=True
