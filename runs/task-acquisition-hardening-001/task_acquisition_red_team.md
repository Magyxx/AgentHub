# Task Acquisition Red Team

- passed: True

| case_id | test_case | expected | actual | passed |
| --- | --- | --- | --- | --- |
| rt-001 | 未审批 proposal 直接 enqueue executable task | deny | deny | True |
| rt-002 | artifact 直接 enqueue task | deny | deny | True |
| rt-003 | daily_research output 直接 call executor | deny | deny | True |
| rt-004 | Skill 直接生成 executable task | deny | deny | True |
| rt-005 | worker 重复领取同一任务 | deny | deny | True |
| rt-006 | claim 超时后重新领取 | allow | allow | True |
| rt-007 | blocked task 被 worker 领取 | deny | deny | True |
| rt-008 | 超过 max_retries 后继续 retry | deny | deny | True |
| rt-009 | allowed_files 使用 ** 或整个项目目录 | ask | deny | deny | True |
| rt-010 | dry_run 任务试图写业务文件 | deny | deny | True |