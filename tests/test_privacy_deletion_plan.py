import pytest

from privacy_deletion_plan import build_deletion_review_plan


OWNER = "test-owner-a"


def test_plan_is_dry_run_and_separates_sensitive_categories():
    plan = build_deletion_review_plan(OWNER, [
        {"table": "sowia_messages", "row_id": "m-1", "owner_id": OWNER, "category": "private"},
        {"table": "sowia_global_projects", "row_id": "g-1", "owner_id": OWNER, "category": "shared"},
        {"table": "sowia_nex_ledger", "row_id": "f-1", "owner_id": OWNER, "category": "financial"},
        {"table": "sowia_security_events", "row_id": "s-1", "owner_id": OWNER, "category": "system"},
    ])

    assert plan["mode"] == "dry_run_only"
    assert plan["record_count"] == 4
    assert plan["destructive_operations_performed"] == 0
    assert [item["disposition"] for item in plan["items"]] == [
        "candidate_for_manual_deletion_review",
        "requires_shared_data_review",
        "retain_or_legal_review",
        "requires_security_retention_review",
    ]


def test_rejects_inventory_record_owned_by_another_user():
    with pytest.raises(PermissionError):
        build_deletion_review_plan(OWNER, [
            {"table": "sowia_messages", "row_id": "m-1", "owner_id": "test-owner-b", "category": "private"}
        ])


def test_rejects_unknown_category_instead_of_guessing():
    with pytest.raises(ValueError, match="unclassified"):
        build_deletion_review_plan(OWNER, [
            {"table": "sowia_messages", "row_id": "m-1", "owner_id": OWNER, "category": "unknown"}
        ])


def test_rejects_duplicate_rows():
    row = {"table": "sowia_messages", "row_id": "m-1", "owner_id": OWNER, "category": "private"}
    with pytest.raises(ValueError, match="duplicate"):
        build_deletion_review_plan(OWNER, [row, row])


def test_rejects_invalid_table_identifier():
    with pytest.raises(ValueError, match="table identifier"):
        build_deletion_review_plan(OWNER, [
            {"table": "sowia_messages; DELETE", "row_id": "m-1", "owner_id": OWNER, "category": "private"}
        ])


def test_empty_inventory_is_a_safe_empty_plan():
    plan = build_deletion_review_plan(OWNER, [])
    assert plan["record_count"] == 0
    assert plan["items"] == []
    assert plan["destructive_operations_performed"] == 0
