from __future__ import annotations

import argparse
import json

from orchestrator.approval_store import SQLiteApprovalStore


def main() -> None:
    args = _parse_args()
    store = SQLiteApprovalStore(args.db)
    if args.command == "list":
        approvals = store.list(status=args.status)
        print(json.dumps(approvals, ensure_ascii=False, indent=2))
    elif args.command == "approve":
        print(json.dumps(store.decide(args.approval_id, "approved"), ensure_ascii=False, indent=2))
    elif args.command == "reject":
        print(json.dumps(store.decide(args.approval_id, "rejected"), ensure_ascii=False, indent=2))


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manage local approval requests.")
    parser.add_argument("--db", default="runs/approvals.db", help="Approval SQLite database")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("--status", choices=["pending", "approved", "rejected"])

    approve_parser = subparsers.add_parser("approve")
    approve_parser.add_argument("approval_id")

    reject_parser = subparsers.add_parser("reject")
    reject_parser.add_argument("approval_id")
    return parser.parse_args()


if __name__ == "__main__":
    main()
