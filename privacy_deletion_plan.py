"""Pure, non-destructive account-closure review planner.

This module does not connect to a database, storage provider, auth service, or
payment provider. It only classifies an already-collected, caller-supplied
inventory. Its output is a review plan, never an executable deletion command.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, Mapping, Any


_CATEGORIES = {
    "private": "candidate_for_manual_deletion_review",
    "shared": "requires_shared_data_review",
    "financial": "retain_or_legal_review",
    "system": "requires_security_retention_review",
}
_TABLE_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def build_deletion_review_plan(
    owner_id: str, records: Iterable[Mapping[str, Any]]
) -> dict[str, Any]:
    """Build a deterministic dry-run review plan for one authenticated owner.

    Each record must explicitly contain table, row_id, owner_id and category.
    The supplied owner_id must match every record. Unknown categories and
    duplicate table/row pairs fail closed. No record is deleted or modified.
    """
    owner = _required_text(owner_id, "owner_id")
    if records is None:
        raise ValueError("records must be an iterable of inventory records")

    items = []
    seen = set()
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise ValueError(f"record {index} must be a mapping")

        table = _required_text(record.get("table"), f"record {index} table")
        if not _TABLE_RE.fullmatch(table):
            raise ValueError(f"record {index} has an invalid table identifier")

        row_id = _required_text(record.get("row_id"), f"record {index} row_id")
        record_owner = _required_text(
            record.get("owner_id"), f"record {index} owner_id"
        )
        if record_owner != owner:
            raise PermissionError(
                f"record {index} does not belong to the requested owner"
            )

        category = _required_text(
            record.get("category"), f"record {index} category"
        ).lower()
        if category not in _CATEGORIES:
            raise ValueError(f"record {index} has an unclassified data category")

        identity = (table, row_id)
        if identity in seen:
            raise ValueError("duplicate table/row identity in inventory")
        seen.add(identity)

        items.append({
            "table": table,
            "row_id": row_id,
            "category": category,
            "disposition": _CATEGORIES[category],
        })

    counts = Counter(item["disposition"] for item in items)
    return {
        "mode": "dry_run_only",
        "owner_id": owner,
        "record_count": len(items),
        "disposition_counts": dict(sorted(counts.items())),
        "items": items,
        "destructive_operations_performed": 0,
        "warning": (
            "Review plan only. No deletion, update, storage removal, "
            "payment action, auth change, or network request was performed."
        ),
    }
