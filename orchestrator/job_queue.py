from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any
from uuid import uuid4

from orchestrator.audit import utc_now


class SQLiteJobQueue:
    def __init__(self, db_path: str | Path = "runs/job_queue.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init(self) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    queue_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def enqueue(self, queue_name: str, payload: dict[str, Any]) -> str:
        job_id = str(uuid4())
        now = utc_now()
        with closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO jobs (job_id, queue_name, status, payload_json, created_at, updated_at)
                VALUES (?, ?, 'queued', ?, ?, ?)
                """,
                (job_id, queue_name, json.dumps(payload, ensure_ascii=False), now, now),
            )
            conn.commit()
        return job_id

    def claim_next(self, queue_name: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT job_id, payload_json FROM jobs
                WHERE queue_name = ? AND status = 'queued'
                ORDER BY created_at LIMIT 1
                """,
                (queue_name,),
            ).fetchone()
            if row is None:
                return None
            now = utc_now()
            conn.execute(
                "UPDATE jobs SET status = 'running', updated_at = ? WHERE job_id = ?",
                (now, row[0]),
            )
            conn.commit()
        return {"job_id": row[0], "payload": json.loads(row[1])}

    def complete(self, job_id: str, result: dict[str, Any]) -> None:
        self._finish(job_id, "success", result)

    def fail(self, job_id: str, result: dict[str, Any]) -> None:
        self._finish(job_id, "failed", result)

    def stats(self) -> dict[str, int]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall()
        return {status: count for status, count in rows}

    def _finish(self, job_id: str, status: str, result: dict[str, Any]) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                UPDATE jobs SET status = ?, result_json = ?, updated_at = ?
                WHERE job_id = ?
                """,
                (status, json.dumps(result, ensure_ascii=False), utc_now(), job_id),
            )
            conn.commit()
