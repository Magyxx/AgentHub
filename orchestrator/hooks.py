from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import uuid4

from orchestrator.audit import utc_now

HookName = Literal[
    "PreToolRequest",
    "PostToolResult",
    "PreExecutorStart",
    "PostExecutorFinish",
    "PreTaskPlanWrite",
    "PostTaskPlanWrite",
    "PreApprovalCreate",
    "PostApprovalDecision",
    "PreMerge",
    "RunStop",
]


@dataclass(frozen=True)
class HookEvent:
    hook_name: HookName
    actor: str
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: f"hook-{uuid4()}")
    created_at: str = field(default_factory=utc_now)


HookHandler = Callable[[HookEvent], None]


class HookEngine:
    """Small governance hook bus for future pre/post tool and executor checks."""

    def __init__(self) -> None:
        self._handlers: dict[HookName, list[HookHandler]] = {}

    def register(self, hook_name: HookName, handler: HookHandler) -> None:
        self._handlers.setdefault(hook_name, []).append(handler)

    def emit(self, hook_name: HookName, *, actor: str, payload: dict[str, Any]) -> HookEvent:
        event = HookEvent(hook_name=hook_name, actor=actor, payload=payload)
        for handler in self._handlers.get(hook_name, []):
            handler(event)
        return event
