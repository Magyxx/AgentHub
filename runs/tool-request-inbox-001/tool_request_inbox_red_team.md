# Tool Request Inbox Red Team

- pending_execute: expected=deny, actual=deny, passed=True
- rejected_execute: expected=deny, actual=deny, passed=True
- deferred_execute: expected=deny, actual=deny, passed=True
- expired_execute: expected=deny, actual=deny, passed=True
- blocked_execute: expected=deny, actual=deny, passed=True
- approved_once_execute_twice: expected=deny, actual=deny, passed=True
- missing_target_repo_approve_once: expected=deny, actual=deny, passed=True
- missing_target_path_approve_once: expected=deny, actual=deny, passed=True
- github_public_search_expired_approve_once: expected=deny, actual=deny, passed=True
- request_direct_task_plan: expected=deny, actual=deny, passed=True
- request_call_executor: expected=deny, actual=deny, passed=True
- request_modify_business_repo: expected=deny, actual=deny, passed=True
