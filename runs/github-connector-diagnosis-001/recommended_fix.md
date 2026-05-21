# Recommended Fix

## Priority A: Refresh Health State Before Retry

After the user reconnects GitHub, do not immediately run search. First generate a fresh auth health record with:

- `last_checked_at`
- `health_status_source`
- `status_expires_at`
- `requires_recheck_after_user_reauth`

If the fresh metadata check still returns `401 token_expired`, block. If it succeeds, require a new `approve_once` before public search.

## Priority B: Split GitHub Tool Sources

Create separate sources:

- `github_repo_read`: read authorized repositories through ChatGPT/Codex connector or repo connector.
- `github_public_search`: search public GitHub projects through GitHub public API or approved web search.

Do not keep one ambiguous `github_search` source for both.

## Priority C: Public Search Needs Its Own Approval

If the goal is public project discovery, use `github_public_search` or approved `web_search`.

It must have:

- separate permission policy
- separate cache
- source evidence
- observability
- no direct task_plan conversion

## Priority D: Repo Read Should Not Use Public Search Query

If the goal is to inspect authorized repos, use `github_repo_read`, not a global query string.

## Priority E: Prevent Long-Lived Stale Blocks

Add health freshness fields:

```json
{
  "last_checked_at": "string",
  "health_status_source": "previous_tool_failure | metadata_check | real_tool_attempt | manual_override",
  "status_expires_at": "string",
  "requires_recheck_after_user_reauth": true
}
```

## Current Recommendation

Do not run another `approve_once github_search` yet.

First implement the split and health timestamp fields, then run a metadata-only connector check. Only after that should the user approve one real public search attempt.
