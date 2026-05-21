from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def score_source(item: dict[str, Any]) -> dict[str, Any]:
    source_ref = str(item.get("source_ref") or item.get("url") or item.get("source_url_or_ref") or "")
    source_type = infer_source_type(source_ref, str(item.get("source_type", "")))
    mode = str(item.get("mode", "dry_run"))
    evidence_level = infer_evidence_level(source_type, mode)
    confidence = {"high": 0.9, "medium": 0.6, "low": 0.25}[evidence_level]
    if source_type == "community":
        confidence = min(confidence, 0.55)
    if mode == "dry_run":
        confidence = min(confidence, 0.2)
    claims = list(item.get("claims", [])) if isinstance(item.get("claims"), list) else []
    return {
        "source_ref": source_ref or "unknown",
        "source_type": source_type,
        "freshness": str(item.get("freshness") or "unknown"),
        "evidence_level": evidence_level,
        "confidence": confidence,
        "dedup_group_id": dedup_group_id(source_ref or json.dumps(item, sort_keys=True)),
        "supports_claims": claims if source_ref and mode != "dry_run" else [],
        "unsupported_claims": [] if source_ref and mode != "dry_run" else claims or ["source missing or dry_run"],
        "requires_human_review": evidence_level != "high" or source_type in {"community", "unknown"},
    }


def dedup_sources(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_group: dict[str, dict[str, Any]] = {}
    for item in items:
        scored = score_source(item)
        group = scored["dedup_group_id"]
        existing = by_group.get(group)
        if existing is None or scored["confidence"] > existing["confidence"]:
            by_group[group] = scored
    return list(by_group.values())


def infer_source_type(source_ref: str, source_type: str = "") -> str:
    value = f"{source_ref} {source_type}".lower()
    if "docs." in value or "official" in value:
        return "official_doc"
    if "github.com" in value:
        return "repo"
    if "arxiv.org" in value:
        return "paper"
    if "news.ycombinator.com" in value or "hn.algolia.com" in value or "reddit.com" in value:
        return "community"
    if "blog" in value or "medium.com" in value:
        return "blog"
    return "unknown"


def infer_evidence_level(source_type: str, mode: str) -> str:
    if mode == "dry_run":
        return "low"
    if source_type in {"official_doc", "repo", "paper"}:
        return "high"
    if source_type == "blog":
        return "medium"
    return "low"


def dedup_group_id(source_ref: str) -> str:
    normalized = source_ref.strip().lower().removesuffix("/")
    return "dedup-" + hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:12]


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def validate() -> dict[str, Any]:
    dry = score_source({"source_ref": "https://example.com", "mode": "dry_run", "claims": ["x"]})
    community = score_source({"source_ref": "https://news.ycombinator.com/item?id=1", "mode": "real_tool"})
    errors = []
    if dry["evidence_level"] != "low":
        errors.append("dry_run cannot exceed low evidence")
    if community["evidence_level"] == "high":
        errors.append("community source cannot be high evidence alone")
    if not dry["unsupported_claims"]:
        errors.append("dry_run claims must be unsupported")
    return {"ok": not errors, "errors": errors}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deduplicate and score source evidence.")
    sub = parser.add_subparsers(dest="command", required=True)
    dedup = sub.add_parser("dedup")
    dedup.add_argument("--input", required=True)
    score = sub.add_parser("score")
    score.add_argument("--input", required=True)
    sub.add_parser("validate")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    if args.command == "dedup":
        print(json.dumps(dedup_sources(load_jsonl(args.input)), ensure_ascii=False, indent=2))
        return
    if args.command == "score":
        print(json.dumps([score_source(item) for item in load_jsonl(args.input)], ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(validate(), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
