# Control Layer Hardening Tests

## Purpose

V1.6.2 hardening verifies that the control layer can safely use review-only Skills, replay checkpoints and audits, and reject privilege escalation attempts before business development resumes.

## Test Areas

1. Skill review-only enablement state.
2. Skill review runner dry-run behavior.
3. Extended permission red team checks.
4. Checkpoint and audit replay.
5. Daily research dry-run boundaries.
6. Registry, permission, hook, and checkpoint integration.

## Commands

```powershell
python -m orchestrator.skill_review_runner validate
python -m orchestrator.checkpoint_replay validate
python -m orchestrator.hardening_report --date 2026-05-20
python -m unittest discover -s tests
```

## Boundary

The hardening tests may use `bytedance_comp` as a read-only scenario name, but must not write to `D:/code/bytedance_comp`.
