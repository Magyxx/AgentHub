from __future__ import annotations

import unittest
from pathlib import Path

from orchestrator.project_profiles import (
    build_plan_from_profile,
    load_project_profile,
    load_task_template,
    parse_vars,
)


class ProjectProfilesTest(unittest.TestCase):
    def test_builds_jiyuju_miniprogram_feature_plan(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = load_task_template("projects/jiyuju/task_templates/miniprogram_feature.json")

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "jiyuju-report-001",
                "feature": "report",
                "feature_name": "举报商品",
                "page": "goods-detail",
            },
            user_requirement="给吉鱼局加一个举报商品功能",
        )

        self.assertEqual(plan["request_id"], "jiyuju-report-001")
        self.assertEqual(len(plan["tasks"]), 3)
        self.assertEqual(plan["tasks"][0]["executor"], "codex_exec")
        self.assertEqual(plan["tasks"][1]["executor"], "aider")
        self.assertIn("cloudfunctions/report/index.js", plan["tasks"][0]["allowed_files"])
        self.assertEqual(
            plan["tasks"][1]["dependencies"],
            ["cloud-report-function-001"],
        )
        self.assertIn(".env", plan["tasks"][0]["forbidden_files"])

    def test_risk_keywords_mark_task_as_needing_approval(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = {
            "template_id": "risk",
            "description": "risk",
            "default_tasks": [
                {
                    "task_id_pattern": "risk-001",
                    "title": "执行 数据库迁移",
                    "role": "db",
                    "executor": "script_executor",
                    "allowed_file_patterns": ["database/migrations/{feature}.sql"],
                    "success_criteria": ["数据库迁移必须审批"],
                }
            ],
        }

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={"feature": "report"},
            user_requirement="数据库迁移",
            request_id="risk-001",
        )

        self.assertTrue(plan["tasks"][0]["needs_approval"])

    def test_missing_template_variable_raises(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = load_task_template("projects/jiyuju/task_templates/miniprogram_feature.json")

        with self.assertRaisesRegex(ValueError, "missing template variable"):
            build_plan_from_profile(
                profile=profile,
                template=template,
                variables={"feature": "report"},
                user_requirement="缺变量",
            )

    def test_parse_vars(self) -> None:
        self.assertEqual(parse_vars(["feature=report", "page=detail"]), {"feature": "report", "page": "detail"})

    def test_simple_executor_alias_maps_to_deepseek_flash(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = load_task_template("projects/jiyuju/task_templates/low_level_review.json")

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "jiyuju-report-review-001",
                "feature": "report",
                "feature_name": "举报商品",
            },
            user_requirement="生成举报商品审查草稿",
        )

        self.assertEqual(plan["tasks"][0]["executor"], "deepseek_flash")
        self.assertEqual(
            plan["tasks"][0]["inputs"]["output_path"],
            "runs/jiyuju-report-review-001/deepseek_review.md",
        )

    def test_mid_executor_pool_maps_to_deepseek_pro_workers(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = load_task_template("projects/jiyuju/task_templates/mid_level_analysis.json")

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "jiyuju-report-mid-001",
                "feature": "report",
                "feature_name": "举报商品",
            },
            user_requirement="分析举报商品功能",
        )

        self.assertEqual(
            [task["executor"] for task in plan["tasks"]],
            ["deepseek_pro_1", "deepseek_pro_2", "deepseek_pro_3"],
        )

    def test_codex_is_used_for_critical_review(self) -> None:
        profile = load_project_profile("projects/jiyuju/project_profile.json")
        template = load_task_template("projects/jiyuju/task_templates/critical_codex_review.json")

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "jiyuju-report-critical-001",
                "feature": "report",
                "feature_name": "举报商品",
            },
            user_requirement="关键节点审批",
        )

        self.assertEqual(plan["tasks"][0]["executor"], "codex_exec")
        self.assertTrue(plan["tasks"][0]["needs_approval"])

    def test_zdh_dual_open_profile_generates_external_project_plan(self) -> None:
        profile = load_project_profile("projects/zdh-academic-materials/project_profile.json")
        template = load_task_template(
            "projects/zdh-academic-materials/task_templates/dual_open_inventory.json"
        )

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "zdh-dual-open-001",
                "scope": "academic",
                "scope_name": "学术材料管理系统",
            },
            user_requirement="迁移 zdh 学术材料管理系统，实现双开",
        )

        self.assertEqual(plan["repo_path"], str(Path("D:/code/zdh").resolve()))
        self.assertEqual(plan["tasks"][0]["executor"], "deepseek_flash")
        self.assertEqual(
            plan["tasks"][0]["allowed_files"],
            ["agent_runs/zdh-dual-open-001/zdh_inventory.md"],
        )
        self.assertIn("academic_management/.env", plan["tasks"][0]["forbidden_files"])

    def test_zdh_parallel_mapping_plan_uses_two_pro_workers_and_flash(self) -> None:
        profile = load_project_profile("projects/zdh-academic-materials/project_profile.json")
        template = load_task_template(
            "projects/zdh-academic-materials/task_templates/parallel_mapping_and_ui_review.json"
        )

        plan = build_plan_from_profile(
            profile=profile,
            template=template,
            variables={
                "request_id": "zdh-parallel-mapping-001",
                "scope": "mapping",
            },
            user_requirement="Run parallel zdh Word mapping, Excel mapping, and UI polish analysis.",
        )

        self.assertEqual(
            [task["executor"] for task in plan["tasks"]],
            ["deepseek_pro_1", "deepseek_pro_2", "deepseek_flash"],
        )
        self.assertEqual(
            [task["allowed_files"][0] for task in plan["tasks"]],
            [
                "agent_runs/zdh-parallel-mapping-001/word_mapping_analysis.md",
                "agent_runs/zdh-parallel-mapping-001/excel_mapping_analysis.md",
                "agent_runs/zdh-parallel-mapping-001/ui_polish_suggestions.md",
            ],
        )
        self.assertEqual(len({task["allowed_files"][0] for task in plan["tasks"]}), 3)
        self.assertIn("academic_management/.env", plan["tasks"][0]["forbidden_files"])


if __name__ == "__main__":
    unittest.main()
