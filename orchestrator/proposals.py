from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, TypedDict
from uuid import uuid4

from orchestrator.audit import utc_now

EvidenceLevel = Literal["primary", "secondary", "community", "inferred", "unknown", "low"]
EvaluationDecision = Literal[
    "adopt",
    "partial",
    "candidate",
    "defer",
    "reject",
    "accept",
    "partially_accept",
    "learning_only",
]
UserDecision = Literal["pending", "approved", "rejected", "deferred"]


class ResearchArtifact(TypedDict, total=False):
    artifact_id: str
    agent_id: str
    title: str
    content: str
    source_summary: str
    source_urls: list[str]
    evidence_level: EvidenceLevel
    expires_at: str
    created_at: str


class CodexEvaluation(TypedDict, total=False):
    evaluation_id: str
    artifact_id: str
    source_artifact_id: str
    decision: EvaluationDecision
    risk_level: Literal["low", "medium", "high"]
    fits_control_layer: bool
    requires_user_approval: bool
    evidence_gaps: list[str]
    recommended_next_action: Literal["create_backlog", "learning_archive", "defer", "reject"]
    rationale: str
    risks: list[str]
    next_actions: list[str]
    created_at: str


class BacklogProposal(TypedDict, total=False):
    proposal_id: str
    source_artifact_id: str
    codex_evaluation: CodexEvaluation
    title: str
    summary: str
    task_plan_hint: dict[str, Any]
    user_decision: UserDecision
    created_at: str
    decided_at: str


def create_research_artifact(
    *,
    agent_id: str,
    title: str,
    content: str,
    source_summary: str,
    evidence_level: EvidenceLevel = "unknown",
    source_urls: list[str] | None = None,
    artifact_id: str | None = None,
) -> ResearchArtifact:
    if not agent_id or not title or not content:
        raise ValueError("agent_id, title, and content are required")
    return {
        "artifact_id": artifact_id or f"artifact-{uuid4()}",
        "agent_id": agent_id,
        "title": title,
        "content": content,
        "source_summary": source_summary,
        "source_urls": source_urls or [],
        "evidence_level": evidence_level,
        "created_at": utc_now(),
    }


def create_codex_evaluation(
    *,
    source_artifact_id: str,
    decision: EvaluationDecision,
    rationale: str,
    risks: list[str] | None = None,
    next_actions: list[str] | None = None,
    risk_level: Literal["low", "medium", "high"] | None = None,
    fits_control_layer: bool = True,
    requires_user_approval: bool | None = None,
    evidence_gaps: list[str] | None = None,
    recommended_next_action: Literal["create_backlog", "learning_archive", "defer", "reject"] | None = None,
    evaluation_id: str | None = None,
) -> CodexEvaluation:
    if not source_artifact_id:
        raise ValueError("source_artifact_id is required")
    if not rationale:
        raise ValueError("rationale is required")
    normalized_risks = risks or []
    inferred_risk: Literal["low", "medium", "high"] = risk_level or ("medium" if normalized_risks else "low")
    inferred_action = recommended_next_action or _recommended_action_for_decision(decision)
    return {
        "evaluation_id": evaluation_id or f"eval-{uuid4()}",
        "artifact_id": source_artifact_id,
        "source_artifact_id": source_artifact_id,
        "decision": decision,
        "risk_level": inferred_risk,
        "fits_control_layer": fits_control_layer,
        "requires_user_approval": requires_user_approval if requires_user_approval is not None else inferred_action == "create_backlog",
        "evidence_gaps": evidence_gaps or [],
        "recommended_next_action": inferred_action,
        "rationale": rationale,
        "risks": normalized_risks,
        "next_actions": next_actions or [],
        "created_at": utc_now(),
    }


def _recommended_action_for_decision(
    decision: EvaluationDecision,
) -> Literal["create_backlog", "learning_archive", "defer", "reject"]:
    if decision in {"adopt", "partial", "candidate", "accept", "partially_accept"}:
        return "create_backlog"
    if decision == "learning_only":
        return "learning_archive"
    if decision == "reject":
        return "reject"
    return "defer"


def create_backlog_proposal(
    *,
    source_artifact_id: str,
    codex_evaluation: CodexEvaluation,
    title: str,
    summary: str,
    task_plan_hint: dict[str, Any] | None = None,
    proposal_id: str | None = None,
) -> BacklogProposal:
    if codex_evaluation.get("source_artifact_id") != source_artifact_id:
        raise ValueError("proposal source_artifact_id must match codex_evaluation")
    return {
        "proposal_id": proposal_id or f"proposal-{uuid4()}",
        "source_artifact_id": source_artifact_id,
        "codex_evaluation": codex_evaluation,
        "title": title,
        "summary": summary,
        "task_plan_hint": task_plan_hint or {},
        "user_decision": "pending",
        "created_at": utc_now(),
    }


def decide_proposal(proposal: BacklogProposal, decision: UserDecision) -> BacklogProposal:
    if decision == "pending":
        raise ValueError("proposal decision must be approved, rejected, or deferred")
    updated = dict(proposal)
    updated["user_decision"] = decision
    updated["decided_at"] = utc_now()
    return updated  # type: ignore[return-value]


def proposal_allows_task_plan(proposal: BacklogProposal) -> bool:
    return proposal.get("user_decision") == "approved"


def require_approved_for_task_plan(proposal: BacklogProposal) -> None:
    if not proposal_allows_task_plan(proposal):
        raise PermissionError("backlog proposal must be approved before task_plan generation")


def save_proposal(proposal: BacklogProposal, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(proposal, ensure_ascii=False, indent=2), encoding="utf-8")


def load_proposal(path: str | Path) -> BacklogProposal:
    return json.loads(Path(path).read_text(encoding="utf-8"))
