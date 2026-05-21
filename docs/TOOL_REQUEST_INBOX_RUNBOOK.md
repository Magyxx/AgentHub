# Tool Request Inbox Runbook

## Purpose

The Tool Request Inbox stores real tool requests before any tool execution. It is an approval queue, not an executor.

## CLI

```powershell
python -m orchestrator.tool_request_inbox list
python -m orchestrator.tool_request_inbox pending
python -m orchestrator.tool_request_inbox show <tool_request_id>
python -m orchestrator.tool_request_inbox decide <tool_request_id> --decision approve_once --reason "..."
python -m orchestrator.tool_request_inbox validate
```

## Rules

- `pending`, `deferred`, `rejected`, `expired`, and `blocked` requests cannot execute.
- `approved_once` can be consumed only once.
- Missing required user inputs block approval.
- `auth_status=expired|missing|disabled` blocks approval.
- `auth_status=unknown` can remain pending but cannot execute.
- Tool results cannot directly generate task_plan or call executor.
