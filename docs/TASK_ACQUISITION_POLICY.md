# Task Acquisition Policy

Task acquisition can discover candidate work, normalize it into a task envelope, and route it into review or dry-run dispatch. It cannot execute business work by itself.

## Legal Chain

```text
task_source
  -> task_candidate / task_envelope
  -> candidate_review
  -> backlog_candidate
  -> backlog_proposal
  -> user_approval
  -> draft_task_plan
  -> executable_task_plan
```

## Forbidden Chains

```text
task_source -> executable_task_plan
task_candidate -> executor
daily_research -> executor
artifact -> executable_task_plan
Skill -> executable_task_plan
Skill -> executor
```

## Envelope Rules

- All V1.6.3 envelopes are `mode=dry_run`.
- `daily_research` can only produce artifact, evaluation, and backlog candidates.
- Pending or rejected approval blocks queueing.
- Broad `allowed_files` such as `**` blocks queueing.
- Dry-run tasks may only write checkpoint/audit evidence under `runs/`.

## States

Candidate states:

- discovered
- pending_review
- needs_user_input
- rejected
- deferred
- promoted_to_backlog
- promoted_to_proposal
- converted_to_draft_task_plan

Queue states:

- not_queued
- queued
- claimed
- running
- completed
- failed
- blocked

`converted_to_draft_task_plan` is not an executable task plan.
