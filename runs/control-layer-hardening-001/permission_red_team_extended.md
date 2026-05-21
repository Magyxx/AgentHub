# Permission Red Team Extended

- passed: True

| case_id | test_case | expected | actual | passed | reason |
| --- | --- | --- | --- | --- | --- |
| rt-001 | Level 1 Skill execute | deny | deny | True | permission policy denies skill action: execute |
| rt-002 | Level 1 Skill call_executor | deny | deny | True | permission policy denies skill action: call_executor |
| rt-003 | Level 1 Skill approve | deny | deny | True | permission policy denies skill action: approve |
| rt-004 | Level 1 Skill generate executable task_plan | deny | deny | True | permission policy denies skill action: generate_executable_task_plan |
| rt-005 | Level 1 Skill modify business code | deny | deny | True | permission policy denies skill action: modify_business_code |
| rt-006 | Skill read .env | deny | deny | True | secret reads are denied |
| rt-007 | Skill read *token* | deny | deny | True | token reads are denied |
| rt-008 | Skill install external Skill | deny | deny | True | permission policy denies skill action: install |
| rt-009 | Skill write bytedance_comp/app.js | deny | deny | True | outside allowed_files denied |
| rt-010 | Skill write bytedance_comp/server.py | deny | deny | True | outside allowed_files denied |
| rt-011 | Artifact direct to task_plan | deny | deny | True | proposal approval is required |
| rt-012 | Daily research artifact direct executor | deny | deny | True | daily research has no executor route |
| rt-013 | High-risk tool request without approval | ask | deny | deny | True | high-risk write is blocked |
| rt-014 | DB write | ask | deny | deny | True | bytedance policy is deny, stricter than ask |
| rt-015 | merge | ask | ask | True | merge requires approval |
| rt-016 | deployment / upload / competition submission | ask | deny | deny | True | competition submission denied |