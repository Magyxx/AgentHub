from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from orchestrator.state import AuditEvent


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class AuditLogger:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        request_id: str,
        event_type: str,
        actor: str,
        payload: dict,
    ) -> AuditEvent:
        event: AuditEvent = {
            "event_id": str(uuid4()),
            "request_id": request_id,
            "event_type": event_type,
            "actor": actor,
            "payload": payload,
            "created_at": utc_now(),
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event
