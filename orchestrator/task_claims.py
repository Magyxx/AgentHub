from __future__ import annotations

from datetime import UTC, datetime


def is_claim_expired(claim_expires_at: str | None, *, now: datetime | None = None) -> bool:
    if not claim_expires_at:
        return False
    current = now or datetime.now(UTC)
    try:
        expires = datetime.fromisoformat(claim_expires_at)
    except ValueError:
        return True
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    return expires <= current
