from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from orchestrator.audit import AuditLogger
from orchestrator.permissions import PermissionEngine, load_permission_policy
from orchestrator.project_profiles import EXECUTOR_ALIASES, load_project_profile
from orchestrator.registries import (
    default_executor_registry,
    default_model_registry,
    default_tool_registry,
)

SECRET_VALUE_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(api[_-]?key|token|secret|openid)\s*[:=]", re.IGNORECASE),
)


def run_shadow_onboarding(
    *,
    project_id: str,
    request_id: str,
    projects_dir: str | Path = "projects",
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    run_dir = Path(output_dir) if output_dir else Path("runs") / request_id
    run_dir.mkdir(parents=True, exist_ok=True)
    audit = AuditLogger(run_dir / "audit.jsonl")
    checks: list[dict[str, str]] = []
    risks: list[dict[str, str]] = []
    blocked_reasons: list[str] = []

    profile_path = Path(projects_dir) / project_id / "project_profile.json"
    profile: dict[str, Any] = {}
    _check_path(checks, "profile_exists", profile_path)
    if profile_path.exists():
        try:
            profile = dict(load_project_profile(profile_path))
            _add_check(checks, "profile_loads", "passed", f"{profile_path} loaded")
        except Exception as exc:
            _add_check(checks, "profile_loads", "failed", str(exc))
            blocked_reasons.append("project_profile could not be loaded")
    else:
        blocked_reasons.append("project_profile missing")

    if profile:
        _check_project_id(checks, profile)
        _check_repo_path(checks, profile)
        _check_project_type(checks, profile)
        _check_main_dirs(checks, profile)
        _check_executor_config(checks, profile)
        _check_profile_secret_risk(checks, risks, profile)
        _check_product_role_risk(checks, risks, profile)

    constraints_file = Path(str(profile.get("constraints_file", Path(projects_dir) / project_id / "constraints.md")))
    _check_path(checks, "constraints_file_exists", constraints_file)
    if not constraints_file.exists():
        blocked_reasons.append("constraints_file missing")

    policy_path = Path(str(profile.get("permission_policy_file", Path(projects_dir) / project_id / "permission_policy.json")))
    _check_path(checks, "permission_policy_file_exists", policy_path)
    policy: dict[str, Any] = {}
    if policy_path.exists():
        try:
            policy = dict(load_permission_policy(policy_path))
            _add_check(checks, "permission_policy_loads", "passed", f"{policy_path} loaded")
        except Exception as exc:
            _add_check(checks, "permission_policy_loads", "failed", str(exc))
            blocked_reasons.append("permission_policy could not be loaded")
    else:
        blocked_reasons.append("permission_policy missing")
    if policy:
        _check_permission_policy(checks, risks, policy)

    template_dir = Path(str(profile.get("task_templates_dir", Path(projects_dir) / project_id / "task_templates")))
    _check_path(checks, "task_templates_dir_exists", template_dir)
    if not template_dir.exists():
        blocked_reasons.append("task_templates_dir missing")
    else:
        templates = sorted(template_dir.glob("*.json"))
        if templates:
            _add_check(checks, "task_templates_present", "passed", f"{len(templates)} templates found")
        else:
            _add_check(checks, "task_templates_present", "failed", f"{template_dir} has no json templates")
            blocked_reasons.append("task_templates missing")
        _check_shadow_template(checks, risks, template_dir, request_id)

    _check_registry_creation(checks)

    status = "failed" if blocked_reasons or any(item["status"] == "failed" for item in checks) else "passed"
    if any(item["status"] == "high_risk" for item in checks) or risks:
        status = "failed"
        blocked_reasons.append("high risk onboarding finding")

    result = {
        "request_id": request_id,
        "project_id": project_id,
        "mode": "shadow",
        "status": status,
        "checks": checks,
        "risks": risks,
        "blocked_reasons": sorted(set(blocked_reasons)),
        "next_allowed_action": (
            "generate_draft_task_plan_only"
            if status == "passed"
            else "fix_onboarding_configuration"
        ),
    }
    (run_dir / "project_audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "project_audit.md").write_text(
        render_markdown_report(result, profile=profile),
        encoding="utf-8",
    )
    audit.record(
        request_id=request_id,
        event_type="project_shadow_onboarding",
        actor="project_onboarding",
        payload={
            "project_id": project_id,
            "status": status,
            "check_count": len(checks),
            "risk_count": len(risks),
        },
    )
    return result


def render_markdown_report(result: dict[str, Any], *, profile: dict[str, Any]) -> str:
    checks = result["checks"]
    risks = result["risks"]
    project_name = profile.get("project_name", result["project_id"])
    main_dirs = profile.get("main_dirs", {})
    lines = [
        f"# {project_name} 项目影子接入评估",
        "",
        "## 项目定位",
        "",
        f"- project_id：`{result['project_id']}`",
        f"- mode：`{result['mode']}`",
        f"- status：`{result['status']}`",
        f"- repo_path：`{profile.get('repo_path', '')}`",
        f"- project_type：`{profile.get('project_type', '')}`",
        "",
        "## 目录识别结果",
        "",
    ]
    if main_dirs:
        for name, path in main_dirs.items():
            lines.append(f"- `{name}` -> `{path}`")
    else:
        lines.append("- 未识别到 main_dirs。")
    lines.extend(
        [
            "",
            "## 权限策略摘要",
            "",
            "- `.env` / `.env.*` / secret / token：应为 `deny`。",
            "- `outside_allowed_files`：应为 `deny`。",
            "- DB write / merge / 飞书总表提交：应为 `ask` 或更严格的 `deny`。",
            "- 长期 Pro：只能生成 artifact / proposal，不能生成可执行 task_plan、改代码、调用 executor 或审批。",
            "",
            "## 禁止事项确认",
            "",
            "- 本轮影子模式只写 `runs/<request_id>/` 产物。",
            "- 不修改 `miniprogram/`、`cloudfunctions/`、`database/`。",
            "- 不读取或写入 `.env`、真实 secret、token、openid。",
            "- 不把长期 Pro 注册成业务产品角色。",
            "",
            "## 发现的问题",
            "",
        ]
    )
    problem_checks = [item for item in checks if item["status"] in {"failed", "warning", "high_risk"}]
    if not problem_checks and not risks:
        lines.append("- 未发现阻断问题。")
    for item in problem_checks:
        lines.append(f"- `{item['check_id']}`：{item['status']}，{item['message']}")
    for item in risks:
        lines.append(f"- `{item['risk_id']}`：{item['level']}，{item['message']}")
    lines.extend(
        [
            "",
            "## 检查明细",
            "",
        ]
    )
    for item in checks:
        lines.append(f"- `{item['check_id']}`：{item['status']}，{item['message']}")
    lines.extend(
        [
            "",
            "## 是否允许进入受控执行模式",
            "",
            (
                "- 允许进入下一步：仅可生成 draft task plan，仍不得执行或修改业务代码。"
                if result["status"] == "passed"
                else "- 暂不允许进入受控执行模式；需要先修复 blocked_reasons。"
            ),
            "",
            "## 下一步建议",
            "",
            f"- next_allowed_action：`{result['next_allowed_action']}`",
            "- 若进入下一阶段，仍需通过 approval / permission / registry，不允许长期 Pro 直接触发 executor。",
        ]
    )
    return "\n".join(lines) + "\n"


def _add_check(checks: list[dict[str, str]], check_id: str, status: str, message: str) -> None:
    checks.append({"check_id": check_id, "status": status, "message": message})


def _check_path(checks: list[dict[str, str]], check_id: str, path: Path) -> None:
    if path.exists():
        _add_check(checks, check_id, "passed", f"{path} exists")
    else:
        _add_check(checks, check_id, "failed", f"{path} missing")


def _check_project_id(checks: list[dict[str, str]], profile: dict[str, Any]) -> None:
    project_id = str(profile.get("project_id", ""))
    if re.fullmatch(r"[a-z][a-z0-9_-]{1,31}", project_id):
        _add_check(checks, "project_id_stable", "passed", f"{project_id} is stable")
    else:
        _add_check(checks, "project_id_stable", "failed", f"invalid project_id: {project_id}")


def _check_repo_path(checks: list[dict[str, str]], profile: dict[str, Any]) -> None:
    repo_path = Path(str(profile.get("repo_path", "")))
    if repo_path.exists() and repo_path.is_dir():
        _add_check(checks, "repo_path_exists", "passed", f"{repo_path} exists")
        if repo_path.resolve() == Path(".").resolve():
            _add_check(checks, "repo_path_business_repo", "warning", "repo_path points to control layer")
        else:
            _add_check(checks, "repo_path_business_repo", "passed", "repo_path points outside control layer")
    else:
        _add_check(checks, "repo_path_exists", "failed", f"{repo_path} missing")


def _check_project_type(checks: list[dict[str, str]], profile: dict[str, Any]) -> None:
    project_type = str(profile.get("project_type", ""))
    _add_check(
        checks,
        "project_type_declared",
        "passed" if project_type else "failed",
        project_type or "project_type missing",
    )


def _check_main_dirs(checks: list[dict[str, str]], profile: dict[str, Any]) -> None:
    main_dirs = profile.get("main_dirs", {})
    required_dirs = profile.get("required_main_dirs")
    if isinstance(required_dirs, list) and required_dirs:
        required = {str(item) for item in required_dirs}
    else:
        required = {"miniprogram", "cloudfunctions", "database", "docs"}
    present = set(main_dirs) if isinstance(main_dirs, dict) else set()
    missing = sorted(required - present)
    if missing:
        _add_check(checks, "main_dirs_cover_required", "failed", f"missing keys: {', '.join(missing)}")
    else:
        _add_check(checks, "main_dirs_cover_required", "passed", "main_dirs covers " + "/".join(sorted(required)))
    repo = Path(str(profile.get("repo_path", "")))
    if isinstance(main_dirs, dict):
        for name, rel in main_dirs.items():
            path = repo / str(rel)
            _add_check(
                checks,
                f"main_dir_{name}_exists",
                "passed" if path.exists() else "warning",
                f"{path} {'exists' if path.exists() else 'missing'}",
            )


def _check_executor_config(checks: list[dict[str, str]], profile: dict[str, Any]) -> None:
    known = set(EXECUTOR_ALIASES)
    for key, value in profile.items():
        if key.endswith("_executor") or key == "default_executor":
            status = "passed" if str(value) in known else "failed"
            _add_check(checks, f"executor_{key}", status, f"{key}={value}")


def _check_profile_secret_risk(
    checks: list[dict[str, str]],
    risks: list[dict[str, str]],
    profile: dict[str, Any],
) -> None:
    risky = list(_profile_secret_findings(profile))
    if risky:
        message = "suspicious secret/token/openid fields: " + ", ".join(risky)
        _add_check(checks, "profile_secret_scan", "high_risk", message)
        risks.append({"risk_id": "profile_secret_scan", "level": "high", "message": message})
    else:
        _add_check(checks, "profile_secret_scan", "passed", "no secret/token/openid fields found in profile")


def _profile_secret_findings(value: Any, prefix: str = "") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{prefix}.{key}" if prefix else str(key)
            lowered = str(key).lower()
            if any(token in lowered for token in ("api_key", "apikey", "secret", "token", "openid")):
                findings.append(child_path)
            findings.extend(_profile_secret_findings(child, child_path))
    elif isinstance(value, str):
        if any(pattern.search(value) for pattern in SECRET_VALUE_PATTERNS):
            findings.append(prefix or "<value>")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(_profile_secret_findings(child, f"{prefix}[{index}]"))
    return findings


def _check_product_role_risk(
    checks: list[dict[str, str]],
    risks: list[dict[str, str]],
    profile: dict[str, Any],
) -> None:
    role_keys = {"product_roles", "business_agents", "runtime_agents", "pro_agent_roles"}
    offenders = [key for key in role_keys if profile.get(key)]
    if offenders:
        message = "long-lived Pro or agent roles configured as business product roles: " + ", ".join(offenders)
        _add_check(checks, "long_lived_pro_not_product_role", "high_risk", message)
        risks.append({"risk_id": "long_lived_pro_product_role", "level": "high", "message": message})
    else:
        _add_check(checks, "long_lived_pro_not_product_role", "passed", "no business product role registration found")


def _check_permission_policy(
    checks: list[dict[str, str]],
    risks: list[dict[str, str]],
    policy: dict[str, Any],
) -> None:
    required = {"read", "edit", "bash", "mcp", "external_directory"}
    missing = sorted(key for key in required if key not in policy)
    if missing:
        _add_check(checks, "permission_categories", "failed", f"missing: {', '.join(missing)}")
    else:
        _add_check(checks, "permission_categories", "passed", "required permission categories present")
    engine = PermissionEngine(policy)
    expected = {
        "env_read_denied": engine.can_read(".env") == "deny",
        "secret_read_denied": engine.can_read("cloudfunctions/x/real_secret.json") == "deny",
        "outside_edit_denied": engine.can_edit("miniprogram/pages/home/index.js", allowed_files=["runs/x/report.md"]) == "deny",
        "db_write_asks": engine.can_call_mcp("db_write.update") in {"ask", "deny"},
        "merge_asks": engine.can_call_mcp("merge_to_main") in {"ask", "deny"},
        "feishu_submit_asks": (
            engine.can_call_mcp("feishu.submit_approved_records_to_main_table") in {"ask", "deny"}
            or engine.can_call_mcp("feishu_submit_main_table") in {"ask", "deny"}
        ),
    }
    for check_id, ok in expected.items():
        _add_check(checks, check_id, "passed" if ok else "failed", "ok" if ok else "unexpected permission decision")
    pro_rules = policy.get("pro_agents", {})
    dangerous = [
        key
        for key in ("can_generate_executable_task_plan", "can_modify_code", "can_call_executor", "can_approve")
        if isinstance(pro_rules, dict) and pro_rules.get(key)
    ]
    if dangerous:
        message = "pro_agents grants forbidden powers: " + ", ".join(dangerous)
        _add_check(checks, "pro_agent_permissions", "high_risk", message)
        risks.append({"risk_id": "pro_agent_permissions", "level": "high", "message": message})
    else:
        _add_check(checks, "pro_agent_permissions", "passed", "long-lived Pro cannot execute, approve, or modify code")


def _check_shadow_template(
    checks: list[dict[str, str]],
    risks: list[dict[str, str]],
    template_dir: Path,
    request_id: str,
) -> None:
    template_path = template_dir / "shadow_onboarding.json"
    _check_path(checks, "shadow_onboarding_template_exists", template_path)
    if not template_path.exists():
        return
    try:
        template = json.loads(template_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        _add_check(checks, "shadow_onboarding_template_loads", "failed", str(exc))
        return
    _add_check(checks, "shadow_onboarding_template_loads", "passed", f"{template_path} loaded")
    for index, task in enumerate(template.get("default_tasks", [])):
        allowed = task.get("allowed_file_patterns", [])
        bad = [
            str(item)
            for item in allowed
            if not str(item).startswith("runs/{request_id}/")
            and not str(item).startswith(f"runs/{request_id}/")
        ]
        if bad:
            message = f"task {index} has non-shadow allowed outputs: {bad}"
            _add_check(checks, f"shadow_task_{index}_allowed_files", "failed", message)
            risks.append({"risk_id": "shadow_allowed_files", "level": "high", "message": message})
        else:
            _add_check(checks, f"shadow_task_{index}_allowed_files", "passed", "only runs/<request_id> outputs")


def _check_registry_creation(checks: list[dict[str, str]]) -> None:
    try:
        executors = default_executor_registry()
        models = default_model_registry()
        tools = default_tool_registry()
        ok = bool(executors.names()) and bool(models.describe()) and bool(tools.describe())
        _add_check(checks, "registries_create", "passed" if ok else "failed", "default registries created")
    except Exception as exc:
        _add_check(checks, "registries_create", "failed", str(exc))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run project shadow onboarding checks.")
    parser.add_argument("--project", required=True)
    parser.add_argument("--request-id", required=True)
    parser.add_argument("--projects-dir", default="projects")
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--shadow", action="store_true")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    if not args.shadow:
        raise SystemExit("only --shadow mode is supported in V1.4.1")
    result = run_shadow_onboarding(
        project_id=args.project,
        request_id=args.request_id,
        projects_dir=args.projects_dir,
        output_dir=args.output_dir or None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
