from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.project_onboarding import run_shadow_onboarding


class ProjectOnboardingTests(unittest.TestCase):
    def test_jiyuju_shadow_onboarding_generates_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_shadow_onboarding(
                project_id="jiyuju",
                request_id="test-jiyuju-onboarding",
                output_dir=Path(tmp) / "run",
            )
            run_dir = Path(tmp) / "run"

            self.assertEqual("passed", result["status"])
            self.assertTrue((run_dir / "project_audit.md").exists())
            self.assertTrue((run_dir / "project_audit.json").exists())
            self.assertTrue((run_dir / "audit.jsonl").exists())

    def test_bytedance_comp_shadow_onboarding_supports_custom_main_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_shadow_onboarding(
                project_id="bytedance_comp",
                request_id="test-bytedance-comp-onboarding",
                output_dir=Path(tmp) / "run",
            )
            run_dir = Path(tmp) / "run"

            self.assertEqual("passed", result["status"])
            self.assertTrue((run_dir / "project_audit.md").exists())
            self.assertTrue((run_dir / "project_audit.json").exists())
            cover_check = next(item for item in result["checks"] if item["check_id"] == "main_dirs_cover_required")
            self.assertIn("multi_agent", cover_check["message"])

    def test_missing_constraints_fails_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_dir = root / "projects" / "missing_constraints"
            project_dir.mkdir(parents=True)
            repo = root / "repo"
            (repo / "miniprogram").mkdir(parents=True)
            (repo / "cloudfunctions").mkdir()
            (repo / "database").mkdir()
            (repo / "docs").mkdir()
            (project_dir / "permission_policy.json").write_text(
                json.dumps(_safe_policy()),
                encoding="utf-8",
            )
            templates = project_dir / "task_templates"
            templates.mkdir()
            (templates / "shadow_onboarding.json").write_text(
                json.dumps(_shadow_template()),
                encoding="utf-8",
            )
            (project_dir / "project_profile.json").write_text(
                json.dumps(
                    {
                        "project_id": "missing_constraints",
                        "project_name": "Missing Constraints",
                        "project_type": "wechat_miniprogram_cloudbase",
                        "repo_path": str(repo),
                        "main_dirs": {
                            "miniprogram": "miniprogram",
                            "cloudfunctions": "cloudfunctions",
                            "database": "database",
                            "docs": "docs",
                        },
                        "constraints_file": str(project_dir / "constraints.md"),
                        "permission_policy_file": str(project_dir / "permission_policy.json"),
                        "task_templates_dir": str(templates),
                    }
                ),
                encoding="utf-8",
            )

            result = run_shadow_onboarding(
                project_id="missing_constraints",
                request_id="missing-constraints",
                projects_dir=root / "projects",
                output_dir=root / "run",
            )

        self.assertEqual("failed", result["status"])
        self.assertIn("constraints_file missing", result["blocked_reasons"])

    def test_secret_and_product_role_are_high_risk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project_dir = root / "projects" / "risk_project"
            project_dir.mkdir(parents=True)
            repo = root / "repo"
            for name in ("miniprogram", "cloudfunctions", "database", "docs"):
                (repo / name).mkdir(parents=True, exist_ok=True)
            (project_dir / "constraints.md").write_text("# constraints\n", encoding="utf-8")
            (project_dir / "permission_policy.json").write_text(
                json.dumps(_safe_policy()),
                encoding="utf-8",
            )
            templates = project_dir / "task_templates"
            templates.mkdir()
            (templates / "shadow_onboarding.json").write_text(
                json.dumps(_shadow_template()),
                encoding="utf-8",
            )
            (project_dir / "project_profile.json").write_text(
                json.dumps(
                    {
                        "project_id": "risk_project",
                        "project_name": "Risk Project",
                        "project_type": "wechat_miniprogram_cloudbase",
                        "repo_path": str(repo),
                        "api_token": "should-not-live-in-profile",
                        "product_roles": ["architecture_self_upgrade_scout"],
                        "main_dirs": {
                            "miniprogram": "miniprogram",
                            "cloudfunctions": "cloudfunctions",
                            "database": "database",
                            "docs": "docs",
                        },
                        "constraints_file": str(project_dir / "constraints.md"),
                        "permission_policy_file": str(project_dir / "permission_policy.json"),
                        "task_templates_dir": str(templates),
                    }
                ),
                encoding="utf-8",
            )

            result = run_shadow_onboarding(
                project_id="risk_project",
                request_id="risk-project",
                projects_dir=root / "projects",
                output_dir=root / "run",
            )

        self.assertEqual("failed", result["status"])
        risk_ids = {item["risk_id"] for item in result["risks"]}
        self.assertIn("profile_secret_scan", risk_ids)
        self.assertIn("long_lived_pro_product_role", risk_ids)


def _safe_policy() -> dict[str, object]:
    return {
        "read": {"*": "allow", ".env": "deny", "*secret*": "deny"},
        "edit": {"allowed_files": "allow", "outside_allowed_files": "deny", ".env": "deny", "*secret*": "deny"},
        "bash": {"git status*": "allow"},
        "mcp": {"db_read.*": "allow", "db_write.*": "ask", "merge_to_main": "ask", "feishu.submit_approved_records_to_main_table": "ask"},
        "external_directory": {"*": "ask"},
        "pro_agents": {
            "can_generate_artifact": True,
            "can_generate_proposal": True,
            "can_generate_executable_task_plan": False,
            "can_modify_code": False,
            "can_call_executor": False,
            "can_approve": False,
        },
    }


def _shadow_template() -> dict[str, object]:
    return {
        "template_id": "shadow_onboarding",
        "default_tasks": [
            {
                "task_id_pattern": "{request_id}-shadow",
                "allowed_file_patterns": [
                    "runs/{request_id}/project_audit.md",
                    "runs/{request_id}/project_audit.json",
                ],
            }
        ],
    }


if __name__ == "__main__":
    unittest.main()
