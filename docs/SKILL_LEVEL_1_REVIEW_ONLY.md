# Level 1 Review-Only Skill

## Definition

Level 1 review-only means a Skill may be used as a control-layer review rubric. It can read approved control-layer context and write review artifacts under `runs/`, but it cannot execute business tasks.

## Allowed

- Review draft task plans.
- Review allowed_files scope.
- Review risk and success criteria.
- Review artifact and backlog state.
- Produce review reports under `runs/`.

## Denied

- execute
- call_executor
- modify_business_code
- generate_executable_task_plan
- approve
- auto_enable
- install external Skill

## Current Level 1 Candidates

- architecture_backlog_triage
- artifact_review_hub
- karpathy-coding-discipline
- project_onboarding_shadow_gate
- task_plan_draft_reviewer

## Disabled

- jiyuju_path_confirmation
- skill_governance_packager

## Promotion Rule

Any move above Level 1 requires explicit user approval and a new permission review. Level 1 approval does not imply execution approval.
