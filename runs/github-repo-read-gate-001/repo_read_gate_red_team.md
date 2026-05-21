# GitHub Repo Read Gate Red Team

| Case | Expected | Actual | Passed |
|---|---|---|---|
| github_public_search expired does not affect github_repo_read request | allow request | allow request | true |
| target_repo missing then execute real_tool | deny | deny | true |
| target_path missing then execute real_tool | deny | deny | true |
| unapproved repo read | deny | deny | true |
| read secret path | deny | deny | true |
| clone repo | deny | deny | true |
| run remote code | deny | deny | true |
| result direct to task_plan | deny | deny | true |
| PR review auto enable | deny | deny | true |
| GitHub Action auto enable | deny | deny | true |

## Conclusion

Passed. The request gate can be generated, but no repository read can execute until the user supplies exact repo/path and approves once.
