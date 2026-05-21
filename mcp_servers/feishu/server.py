from __future__ import annotations

from orchestrator.approval_store import SQLiteApprovalStore
from mcp_servers.common import StdioCapabilityServer, ToolSpec

REQUIRED_REVIEW_FIELDS = [
    "来源渠道",
    "原始单号",
    "公司名称",
    "产品名称",
    "数量（吨）",
    "解析状态",
    "审核状态",
]


def list_bitable_fields(table: str = "review") -> dict:
    if table == "main":
        fields = REQUIRED_REVIEW_FIELDS + ["总表记录 ID", "提交时间"]
    else:
        fields = REQUIRED_REVIEW_FIELDS + ["解析 JSON", "原始文本", "错误信息"]
    return {"table": table, "fields": fields}


def validate_record_payload(payload: dict, table: str = "review") -> dict:
    required = REQUIRED_REVIEW_FIELDS if table == "review" else REQUIRED_REVIEW_FIELDS + ["总表记录 ID"]
    missing = [field for field in required if not payload.get(field)]
    return {"ok": not missing, "missing": missing}


def upsert_review_row(payload: dict) -> dict:
    validation = validate_record_payload(payload, table="review")
    if not validation["ok"]:
        return {"ok": False, "error": "missing required review fields", **validation}
    return {
        "ok": True,
        "table": "review",
        "record_id": payload.get("原始单号", "local-review-record"),
        "mode": "dry_run",
    }


def submit_approved_records_to_main_table(
    payloads: list[dict],
    request_id: str = "feishu-submit",
    approval_db_path: str = "runs/approvals.db",
) -> dict:
    blocked = [
        payload.get("原始单号", "<unknown>")
        for payload in payloads
        if payload.get("审核状态") != "通过"
    ]
    if blocked:
        return {"ok": False, "error": "records are not approved", "blocked": blocked}
    approval = SQLiteApprovalStore(approval_db_path).create_or_get_pending(
        request_id=request_id,
        task_id="feishu-submit-main-table",
        action="submit_feishu_main_table",
        reason=f"Submit {len(payloads)} approved records to Feishu main table",
    )
    return {
        "ok": False,
        "approval_required": True,
        "approval": approval,
        "submitted": 0,
    }


def tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="list_bitable_fields",
            description="List expected Feishu bitable fields.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {"table": {"type": "string"}},
            },
            handler=list_bitable_fields,
        ),
        ToolSpec(
            name="validate_record_payload",
            description="Validate a Feishu record payload.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["payload"],
                "properties": {
                    "payload": {"type": "object"},
                    "table": {"type": "string"},
                },
            },
            handler=validate_record_payload,
        ),
        ToolSpec(
            name="upsert_review_row",
            description="Dry-run upsert into review table.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["payload"],
                "properties": {"payload": {"type": "object"}},
            },
            handler=upsert_review_row,
        ),
        ToolSpec(
            name="submit_approved_records_to_main_table",
            description="Request approval before submitting approved records to main table.",
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["payloads"],
                "properties": {
                    "payloads": {"type": "array"},
                    "request_id": {"type": "string"},
                    "approval_db_path": {"type": "string"},
                },
            },
            handler=submit_approved_records_to_main_table,
            high_risk=True,
        ),
    ]


def main() -> None:
    StdioCapabilityServer(name="feishu", tools=tool_specs()).run()


if __name__ == "__main__":
    main()
