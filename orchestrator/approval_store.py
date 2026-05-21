from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from orchestrator.audit import utc_now
from orchestrator.state import ApprovalRequest


class SQLiteApprovalStore:
    def __init__(self, db_path: str | Path = "runs/approvals.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init(self) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approvals (
                    approval_id TEXT PRIMARY KEY,
                    request_id TEXT,
                    task_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    decided_at TEXT
                )
                """
            )
            conn.commit()

    def create(
        self,
        *,
        task_id: str,
        action: str,
        reason: str,
        request_id: str | None = None,
    ) -> ApprovalRequest:
        approval: ApprovalRequest = {
            "approval_id": str(uuid4()),
            "task_id": task_id,
            "action": action,
            "reason": reason,
            "status": "pending",
            "created_at": utc_now(),
        }
        if request_id:
            approval["request_id"] = request_id
        with closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO approvals (
                    approval_id, request_id, task_id, action, reason, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    approval["approval_id"],
                    approval.get("request_id"),
                    approval["task_id"],
                    approval["action"],
                    approval["reason"],
                    approval["status"],
                    approval["created_at"],
                ),
            )
            conn.commit()
        return approval

    def create_or_get_pending(
        self,
        *,
        task_id: str,
        action: str,
        reason: str,
        request_id: str | None = None,
    ) -> ApprovalRequest:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT approval_id, request_id, task_id, action, reason, status, created_at, decided_at
                FROM approvals
                WHERE task_id = ? AND action = ? AND status = 'pending'
                  AND (request_id IS ? OR request_id = ?)
                ORDER BY created_at LIMIT 1
                """,
                (task_id, action, request_id, request_id),
            ).fetchone()
        if row is not None:
            return self._row_to_approval(row)
        return self.create(task_id=task_id, action=action, reason=reason, request_id=request_id)

    def list(self, status: str | None = None) -> list[ApprovalRequest]:
        query = (
            "SELECT approval_id, request_id, task_id, action, reason, status, created_at, decided_at "
            "FROM approvals"
        )
        params: tuple[str, ...] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY created_at"
        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_approval(row) for row in rows]

    def decide(self, approval_id: str, status: str) -> ApprovalRequest:
        if status not in {"approved", "rejected"}:
            raise ValueError("status must be approved or rejected")
        decided_at = utc_now()
        with closing(self._connect()) as conn:
            conn.execute(
                "UPDATE approvals SET status = ?, decided_at = ? WHERE approval_id = ?",
                (status, decided_at, approval_id),
            )
            row = conn.execute(
                """
                SELECT approval_id, request_id, task_id, action, reason, status, created_at, decided_at
                FROM approvals WHERE approval_id = ?
                """,
                (approval_id,),
            ).fetchone()
            conn.commit()
        if row is None:
            raise KeyError(f"approval not found: {approval_id}")
        return self._row_to_approval(row)

    def _row_to_approval(self, row: tuple) -> ApprovalRequest:
        approval: ApprovalRequest = {
            "approval_id": row[0],
            "task_id": row[2],
            "action": row[3],
            "reason": row[4],
            "status": row[5],
            "created_at": row[6],
        }
        if row[1]:
            approval["request_id"] = row[1]
        if row[7]:
            approval["decided_at"] = row[7]
        return approval
