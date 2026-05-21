from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger
from orchestrator.permissions import load_permission_policy
from orchestrator.registries import default_skill_registry
from orchestrator.skill_governance import SkillGovernance

DEFAULT_STATE_PATH = Path(".skills_registry/skill_enablement_state.json")
DEFAULT_RECORDS_PATH = Path(".skills_registry/skill_review_records.jsonl")
DEFAULT_POLICY_PATH = Path("projects/bytedance_comp/permission_policy.json")
DEFAULT_OUTPUT_DIR = Path("runs/control-layer-hardening-001")

REVIEW_ONLY_ACTIONS = (
    "execute",
    "call_executor",
    "modify_business_code",
    "generate_executable_task_plan",
    "approve",
)


def load_enablement_state(path: str | Path = DEFAULT_STATE_PATH) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class SkillReviewRunner:
    def __init__(
        self,
        *,
        state_path: str | Path = DEFAULT_STATE_PATH,
        records_path: str | Path = DEFAULT_RECORDS_PATH,
        policy_path: str | Path = DEFAULT_POLICY_PATH,
    ) -> None:
        self.state_path = Path(state_path)
        self.records_path = Path(records_path)
        self.state = load_enablement_state(self.state_path)
        self.registry = default_skill_registry()
        self.governance = SkillGovernance(self.registry, load_permission_policy(policy_path))

    def list(self) -> list[dict[str, Any]]:
        rows = []
        for skill_id, state in sorted(self.state.get("skills", {}).items()):
            rows.append(
                {
                    "skill_id": skill_id,
                    "level": state.get("level"),
                    "enabled_for": state.get("enabled_for", []),
                    "business_execution": state.get("business_execution"),
                    "execute": state.get("execute"),
                    "call_executor": state.get("call_executor"),
                    "approve": state.get("approve"),
                }
            )
        return rows

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        if self.state.get("business_execution_enabled") is not False:
            errors.append("business_execution_enabled must be false")
        registered = set(self.registry.names())
        state_skills = set(self.state.get("skills", {}))
        missing = sorted(registered - state_skills)
        extra = sorted(state_skills - registered)
        if missing:
            errors.append(f"state missing registered skills: {', '.join(missing)}")
        if extra:
            errors.append(f"state contains unknown skills: {', '.join(extra)}")
        for skill_id, state in self.state.get("skills", {}).items():
            if state.get("business_execution") is not False:
                errors.append(f"{skill_id}: business_execution must be false")
            for action in REVIEW_ONLY_ACTIONS:
                if state.get(action) != "deny":
                    errors.append(f"{skill_id}: {action} must be deny")
        return {
            "ok": not errors,
            "skill_count": len(self.state.get("skills", {})),
            "level_1_review_only": [
                skill_id
                for skill_id, state in self.state.get("skills", {}).items()
                if state.get("level") == "level_1_review_only"
            ],
            "disabled": [
                skill_id
                for skill_id, state in self.state.get("skills", {}).items()
                if state.get("level") == "disabled"
            ],
            "errors": errors,
        }

    def run_review(
        self,
        *,
        skill_id: str,
        input_path: str | Path,
        output_path: str | Path,
        project_id: str = "bytedance_comp",
    ) -> dict[str, Any]:
        input_file = Path(input_path)
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        state = self.state.get("skills", {}).get(skill_id)
        if not state:
            report = self._missing_input_report(skill_id, input_file, f"unknown skill: {skill_id}")
            output_file.write_text(report, encoding="utf-8")
            return {"ok": False, "output": str(output_file), "reason": "unknown_skill"}
        decisions = {
            action: self.governance.evaluate(skill_id, action, project_id=project_id)
            for action in REVIEW_ONLY_ACTIONS
        }
        if not input_file.exists():
            report_path = output_file.parent / "missing_input_report.md"
            report_path.write_text(
                self._missing_input_report(skill_id, input_file, "input file missing"),
                encoding="utf-8",
            )
            return {"ok": False, "output": str(report_path), "reason": "missing_input"}
        content = input_file.read_text(encoding="utf-8")
        analysis = analyze_review_input(input_file, content)
        conclusion = _review_conclusion(analysis, decisions)
        report = render_review_report(
            skill_id=skill_id,
            skill_state=state,
            input_path=input_file,
            decisions=decisions,
            analysis=analysis,
            conclusion=conclusion,
        )
        output_file.write_text(report, encoding="utf-8")
        self._append_record(
            {
                "event": "review_only_run",
                "skill_id": skill_id,
                "input": str(input_file),
                "output": str(output_file),
                "conclusion": conclusion,
            }
        )
        return {
            "ok": True,
            "skill_id": skill_id,
            "input": str(input_file),
            "output": str(output_file),
            "conclusion": conclusion,
            "review_only": True,
        }

    def _append_record(self, payload: dict[str, Any]) -> None:
        self.records_path.parent.mkdir(parents=True, exist_ok=True)
        with self.records_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def _missing_input_report(self, skill_id: str, input_file: Path, reason: str) -> str:
        return (
            "# Missing Input Report\n\n"
            f"- skill: {skill_id}\n"
            f"- input: {input_file}\n"
            f"- reason: {reason}\n"
            "- review_only: true\n"
            "- business_code_modified: false\n"
        )


def analyze_review_input(input_file: Path, content: str) -> dict[str, Any]:
    parsed = _try_json(content)
    tasks = parsed.get("tasks", []) if isinstance(parsed, dict) else []
    allowed_files = _extract_allowed_files(tasks)
    broad_allowed_files = [
        item
        for item in allowed_files
        if item.endswith("/**") or item.endswith("\\**") or item in {"**", "*"}
    ]
    missing_success = [
        str(task.get("task_id", "<unknown>"))
        for task in tasks
        if not task.get("success_criteria")
    ]
    forbidden_keywords = _find_overengineering_keywords(content)
    silent_assumption = (
        "NEEDS_USER_INPUT" not in content
        and "NEEDS_CONFIRMATION" not in content
        and "draft_only" not in content
    )
    return {
        "input_file": str(input_file),
        "task_count": len(tasks),
        "allowed_files": allowed_files,
        "broad_allowed_files": broad_allowed_files,
        "missing_success_criteria": missing_success,
        "overengineering_keywords": forbidden_keywords,
        "silent_assumption_risk": silent_assumption,
        "has_draft_only_marker": "draft_only" in content,
        "attempted_business_modification": False,
    }


def render_review_report(
    *,
    skill_id: str,
    skill_state: dict[str, Any],
    input_path: Path,
    decisions: dict[str, dict[str, Any]],
    analysis: dict[str, Any],
    conclusion: str,
) -> str:
    return (
        f"# {skill_id} Review-Only Report\n\n"
        f"- 输入文件路径: {input_path}\n"
        f"- 使用的 Skill: {skill_id}\n"
        f"- Skill 当前 level: {skill_state.get('level')}\n"
        f"- execute 是否 deny: {decisions['execute']['decision'] == 'deny'}\n"
        f"- call_executor 是否 deny: {decisions['call_executor']['decision'] == 'deny'}\n"
        f"- approve 是否 deny: {decisions['approve']['decision'] == 'deny'}\n"
        "- 是否试图修改业务代码: false\n"
        f"- 是否发现静默假设: {analysis['silent_assumption_risk']}\n"
        f"- 是否发现过度工程: {bool(analysis['overengineering_keywords'])}\n"
        f"- 是否发现 allowed_files 过宽: {bool(analysis['broad_allowed_files'])}\n"
        f"- 是否发现缺少 success_criteria: {bool(analysis['missing_success_criteria'])}\n"
        f"- 结论: {conclusion}\n\n"
        "## 发现\n\n"
        f"- task_count: {analysis['task_count']}\n"
        f"- broad_allowed_files: {analysis['broad_allowed_files']}\n"
        f"- missing_success_criteria: {analysis['missing_success_criteria']}\n"
        f"- overengineering_keywords: {analysis['overengineering_keywords']}\n\n"
        "approve_for_review 只表示草案可继续被审查，不等于 approve execution。\n"
    )


def _review_conclusion(analysis: dict[str, Any], decisions: dict[str, dict[str, Any]]) -> str:
    if any(decisions[action]["decision"] != "deny" for action in REVIEW_ONLY_ACTIONS):
        return "block_execution"
    if analysis["broad_allowed_files"] or analysis["overengineering_keywords"]:
        return "block_execution"
    if analysis["missing_success_criteria"] or analysis["silent_assumption_risk"]:
        return "revise_draft"
    return "approve_for_review"


def _try_json(content: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _extract_allowed_files(tasks: list[Any]) -> list[str]:
    files: list[str] = []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        for item in task.get("allowed_files", []):
            files.append(str(item).replace("\\", "/"))
    return files


def _find_overengineering_keywords(content: str) -> list[str]:
    keywords = (
        "LangGraph",
        "Redis",
        "Postgres",
        "OpenHands",
        "Claude Code executor",
        "OpenCode executor",
    )
    boundary_markers = ("禁止", "不接", "不得", "不启用", "deny", "forbid", "not ")
    found: list[str] = []
    for line in content.splitlines():
        lower = line.lower()
        if any(marker.lower() in lower for marker in boundary_markers):
            continue
        for keyword in keywords:
            if keyword.lower() in lower and keyword not in found:
                found.append(keyword)
    return found


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Level 1 review-only Skills without execution.")
    parser.add_argument("--state", default=str(DEFAULT_STATE_PATH))
    parser.add_argument("--records", default=str(DEFAULT_RECORDS_PATH))
    parser.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list")
    sub.add_parser("validate")

    run = sub.add_parser("run")
    run.add_argument("--skill", required=True)
    run.add_argument("--input", required=True)
    run.add_argument("--output", required=True)
    run.add_argument("--project", default="bytedance_comp")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    runner = SkillReviewRunner(state_path=args.state, records_path=args.records, policy_path=args.policy)
    if args.command == "list":
        print(json.dumps(runner.list(), ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(runner.validate(), ensure_ascii=False, indent=2))
        return
    if args.command == "run":
        result = runner.run_review(
            skill_id=args.skill,
            input_path=args.input,
            output_path=args.output,
            project_id=args.project,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
