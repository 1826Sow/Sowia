import pytest

from privacy_account_closure_state import (
    AUTH_DELETION_READINESS_FIELDS,
    TERMINAL_STATES,
    validate_closure_transition,
)


def test_normal_early_transition_is_allowed():
    validate_closure_transition("requested", "identity_verified")


def test_reauthentication_path_is_allowed():
    validate_closure_transition("requested", "reauth_required")
    validate_closure_transition("reauth_required", "identity_verified")


def test_unknown_transition_is_rejected():
    with pytest.raises(ValueError, match="Transition not allowed"):
        validate_closure_transition("requested", "auth_deletion_pending")


def test_terminal_states_cannot_transition():
    for state in TERMINAL_STATES:
        with pytest.raises(ValueError, match="Terminal state"):
            validate_closure_transition(state, "review_pending")


def test_auth_deletion_is_blocked_without_readiness_checks():
    with pytest.raises(ValueError, match="readiness checks incomplete"):
        validate_closure_transition("auth_deletion_ready", "auth_deletion_pending")


def test_auth_deletion_requires_every_check_to_be_exact_true():
    readiness = {field: True for field in AUTH_DELETION_READINESS_FIELDS}
    readiness["foreign_keys_resolved"] = False
    with pytest.raises(ValueError, match="foreign_keys_resolved"):
        validate_closure_transition(
            "auth_deletion_ready",
            "auth_deletion_pending",
            readiness=readiness,
        )


def test_auth_deletion_is_allowed_only_when_all_checks_are_true():
    readiness = {field: True for field in AUTH_DELETION_READINESS_FIELDS}
    assert validate_closure_transition(
        "auth_deletion_ready",
        "auth_deletion_pending",
        readiness=readiness,
    ) is None


def test_completed_requires_no_retained_data():
    with pytest.raises(ValueError, match="retention_confirmed=False"):
        validate_closure_transition(
            "auth_deletion_pending",
            "completed",
            retention_confirmed=True,
        )


def test_completed_with_retention_requires_explicit_confirmation():
    with pytest.raises(ValueError, match="retention_confirmed=True"):
        validate_closure_transition(
            "auth_deletion_pending",
            "completed_with_retention",
            retention_confirmed=False,
        )


def test_validated_retention_completion_is_allowed():
    assert validate_closure_transition(
        "auth_deletion_pending",
        "completed_with_retention",
        retention_confirmed=True,
    ) is None


def test_retryable_failure_can_resume_review():
    validate_closure_transition("failed_retryable", "review_pending")


def test_retryable_failure_cannot_skip_to_completion():
    with pytest.raises(ValueError, match="Transition not allowed"):
        validate_closure_transition("failed_retryable", "completed")

@pytest.mark.parametrize(
    ("current", "next_state"),
    [
        ("review_pending", "auth_deletion_ready"),
        ("external_actions_pending", "auth_deletion_ready"),
        ("private_cleanup_pending", "auth_deletion_ready"),
        ("manual_review_required", "auth_deletion_ready"),
        ("failed_retryable", "auth_deletion_ready"),
        ("failed_retryable", "auth_deletion_pending"),
    ],
)
def test_deletion_cannot_skip_shared_data_review(current, next_state):
    with pytest.raises(ValueError, match="Transition not allowed"):
        validate_closure_transition(current, next_state)


def test_shared_data_review_is_required_before_deletion_readiness():
    validate_closure_transition("review_pending", "shared_data_review")
    validate_closure_transition("shared_data_review", "auth_deletion_ready")
