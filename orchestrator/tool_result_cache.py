from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

ToolCacheMode = Literal["dry_run", "fixture", "real_tool", "manual"]
EvidenceLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class ToolResultCache:
    root: Path = Path("runs/tool_cache")

    def put(
        self,
        *,
        tool_name: str,
        query: dict[str, Any],
        mode: ToolCacheMode,
        summary: str,
        raw_result: str | None = None,
        source_url_or_ref: str | None = None,
        evidence_level: EvidenceLevel = "low",
        failure_reason: str | None = None,
        expires_at: str | None = None,
    ) -> dict[str, Any]:
        if mode == "dry_run" and evidence_level != "low":
            raise ValueError("dry_run cache evidence_level must be low")
        if _contains_secretish(json.dumps(query, ensure_ascii=False) + summary + (raw_result or "")):
            raise ValueError("cache payload appears to contain secret/token/credential")
        day = date.today().isoformat()
        cache_id = f"tool-cache-{uuid4()}"
        query_hash = _query_hash(tool_name, query)
        day_dir = self.root / day
        day_dir.mkdir(parents=True, exist_ok=True)
        raw_path = None
        if raw_result is not None:
            raw_file = day_dir / f"{cache_id}.raw.txt"
            raw_file.write_text(raw_result, encoding="utf-8")
            raw_path = str(raw_file)
        record = {
            "cache_id": cache_id,
            "tool_name": tool_name,
            "query_hash": query_hash,
            "query_summary": _query_summary(query),
            "mode": mode,
            "source_url_or_ref": source_url_or_ref,
            "raw_result_path": raw_path,
            "summary": summary,
            "created_at": datetime.now(UTC).isoformat(),
            "expires_at": expires_at,
            "evidence_level": evidence_level,
            "failure_reason": failure_reason,
            "requires_real_tool_run": mode in {"dry_run", "fixture"} or failure_reason is not None,
            "reused_cache": False,
        }
        (day_dir / f"{cache_id}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record

    def list(self) -> list[dict[str, Any]]:
        records = []
        if not self.root.exists():
            return records
        for path in sorted(self.root.glob("*/*.json")):
            records.append(json.loads(path.read_text(encoding="utf-8")))
        return records

    def show(self, cache_id: str) -> dict[str, Any] | None:
        for item in self.list():
            if item.get("cache_id") == cache_id:
                return item
        return None

    def find(self, *, tool_name: str, query: dict[str, Any]) -> dict[str, Any] | None:
        query_hash = _query_hash(tool_name, query)
        for item in reversed(self.list()):
            if item.get("tool_name") == tool_name and item.get("query_hash") == query_hash:
                found = dict(item)
                found["reused_cache"] = True
                return found
        return None

    def purge_expired(self, *, dry_run: bool = True) -> dict[str, Any]:
        now = datetime.now(UTC)
        expired = []
        for item in self.list():
            expires_at = item.get("expires_at")
            if not expires_at:
                continue
            try:
                expires = datetime.fromisoformat(str(expires_at))
            except ValueError:
                continue
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=UTC)
            if expires <= now:
                expired.append(item["cache_id"])
        return {"dry_run": dry_run, "expired_cache_ids": expired, "deleted_count": 0 if dry_run else len(expired)}

    def validate(self) -> dict[str, Any]:
        errors: list[str] = []
        for item in self.list():
            if item.get("mode") == "dry_run" and item.get("evidence_level") != "low":
                errors.append(f"{item.get('cache_id')}: dry_run evidence must be low")
            if item.get("failure_reason") == "" or (item.get("failure_reason") is None and item.get("mode") == "real_tool" and not item.get("source_url_or_ref")):
                errors.append(f"{item.get('cache_id')}: real_tool success needs source_url_or_ref")
            if _contains_secretish(json.dumps(item, ensure_ascii=False)):
                errors.append(f"{item.get('cache_id')}: secret-like content detected")
        return {"ok": not errors, "cache_count": len(self.list()), "errors": errors}


def _query_hash(tool_name: str, query: dict[str, Any]) -> str:
    payload = json.dumps({"tool": tool_name, "query": query}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _query_summary(query: dict[str, Any]) -> str:
    return " ".join(f"{key}={value}" for key, value in sorted(query.items()))[:300]


def _contains_secretish(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in ("secret=", "token=", "credential=", "api_key=", "apikey="))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage dry-run/fixture/real-tool result cache.")
    parser.add_argument("--root", default="runs/tool_cache")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    show = sub.add_parser("show")
    show.add_argument("cache_id")
    sub.add_parser("validate")
    purge = sub.add_parser("purge-expired")
    purge.add_argument("--dry-run", action="store_true")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    cache = ToolResultCache(Path(args.root))
    if args.command == "list":
        print(json.dumps(cache.list(), ensure_ascii=False, indent=2))
        return
    if args.command == "show":
        print(json.dumps(cache.show(args.cache_id) or {"ok": False, "error": "not found"}, ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        print(json.dumps(cache.validate(), ensure_ascii=False, indent=2))
        return
    if args.command == "purge-expired":
        print(json.dumps(cache.purge_expired(dry_run=args.dry_run or True), ensure_ascii=False, indent=2))
        return


if __name__ == "__main__":
    main()
