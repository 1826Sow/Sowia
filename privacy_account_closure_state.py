"""Pure state-transition guard for the SOW IA account-closure workflow.

This module deliberately has no database, network, filesystem, Auth, Storage,
or payment integrations. It validates workflow transitions only.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


TERMINAL_STATES = frozenset({"completed", "completed_with_retention", "cancelled"})

ALLOWED_TRANSITIONS = {
    "requested": {"reauth_required", "identity_verified", "cancelled"},
    "reauth_required": {"identity_verified", "cancelled"},
    "identity_verified": {"export_pending", "review_pending", "cancelled"},
    "export_pending": {"review_pending", "failed_retryable", "manual_review_required"},
    "review_pending": {
        "external_actions_pending",
        "private_cleanup_pending",
        "shared_data_review",
        "retention_hold",
        "auth_deletion_ready",
        "manual_review_required",
        "failed_retryable",
    },
    "external_actions_pending": {
        "private_cleanup_pending",
        "shared_data_review",
        "retention_hold",
        "failed_retryable",
        "manual_review_required",
    },
    "private_cleanup_pending": {
        "shared_data_review",
        "retention_hold",
        "auth_deletion_ready",
        "failed_retryable",
        "manual_review_required",
    },
    "shared_data_review": {
        "retention_hold",
        "auth_deletion_ready",
        "manual_review_required",
        "failed_retryable",
    },
    "retention_hold": {"auth_deletion_ready", "manual_review_required"},
    "auth_deletion_ready": {"auth_deletion_pending", "manual_review_required"},
    "auth_deletion_pending": {
        "completed",
        "completed_with_retention",
        "failed_retryable",
        "manual_review_required",
    },
    "failed_retryable": {
        "export_pending",
        "review_pending",
        "external_actions_pending",
        "private_cleanup_pending",
        "shared_data_review",
        "retention_hold",
        "auth_deletion_ready",
        "auth_deletion_pending",
        "manual_review_required",
        "cancelled",
    },
    "manual_review_required": {
        "review_pending",
        "shared_data_review",
        "retention_hold",
        "auth_deletion_ready",
        "cancelled",
    },
}

AUTH_DELETION_READINESS_FIELDS = (
    "private_data_resolved",
    "storage_resolved",
    "sessions_revoked",
    "subscriptions_resolved",
    "shared_data_resolved",
    "foreign_keys_resolved",
    "retention_decisions_validated",
    "external_actions_resolved",
)


def validate_closure_transition(
    current_state: str,
    next_state: str,
    *,
    readiness: Mapping[str, Any] | None = None,
    retention_confirmed: bool | None = None,
) -> None:
    """Raise ValueError when a proposed state transition violates the policy."""
    if current_state in TERMINAL_STATES:
        raise ValueError(f"Terminal state cannot transition: {current_state}")

    if next_state not in ALLOWED_TRANSITIONS.get(current_state, set()):
        raise ValueError(f"Transition not allowed: {current_state} -> {next_state}")

    if next_state == "auth_deletion_pending":
        checks = readiness or {}
        missing = [
            field for field in AUTH_DELETION_READINESS_FIELDS
            if checks.get(field) is not True
        ]
        if missing:
            raise ValueError(
                "Auth deletion is blocked; readiness checks incomplete: "
                + ", ".join(missing)
            )

    if next_state == "completed":
        if retention_confirmed is not False:
            raise ValueError(
                "completed requires retention_confirmed=False; "
                "use completed_with_retention for validated retention"
            )

    if next_state == "completed_with_retention":
        if retention_confirmed is not True:
            raise ValueError(
                "completed_with_retention requires retention_confirmed=True"
            )
