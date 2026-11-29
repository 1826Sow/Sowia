"""Tests for Supabase password recovery helpers."""
import pytest
import sowia_supabase_auth as auth


def test_password_recovery_uses_https_redirect_and_normalizes_email():
    calls = []

    class ClientAuth:
        def reset_password_for_email(self, email, options=None):
            calls.append((email, options))
            return "requested"

    client = type("Client", (), {"auth": ClientAuth()})()
    result = auth.request_password_recovery(
        client, "  USER@EXAMPLE.COM ", "https://sowia.example/"
    )
    assert result == "requested"
    assert calls == [(
        "user@example.com",
        {"redirect_to": "https://sowia.example/"},
    )]


@pytest.mark.parametrize("email", ["", "invalid", "x" * 255, "a@b"])
def test_password_recovery_rejects_invalid_email(email):
    with pytest.raises(ValueError, match="Adresse e-mail invalide"):
        auth.request_password_recovery(object(), email, "https://sowia.example/")


def test_password_recovery_rejects_non_https_redirect():
    with pytest.raises(ValueError, match="HTTPS"):
        auth.request_password_recovery(
            object(), "user@example.com", "http://sowia.example/"
        )


def test_recovered_password_updates_supabase_user():
    calls = []

    class ClientAuth:
        def update_user(self, attributes):
            calls.append(attributes)
            return "updated"

    client = type("Client", (), {"auth": ClientAuth()})()
    assert auth.update_recovered_password(client, "a-secure-password") == "updated"
    assert calls == [{"password": "a-secure-password"}]


def test_recovered_password_requires_eight_characters():
    with pytest.raises(ValueError, match="au moins 8 caractères"):
        auth.update_recovered_password(object(), "short")


def test_recovery_otp_type_is_supported():
    calls = []

    class ClientAuth:
        def verify_otp(self, payload):
            calls.append(payload)
            return "verified"

    client = type("Client", (), {"auth": ClientAuth()})()
    assert auth.complete_email_magic_link(client, "one-time-recovery-token", "recovery") == "verified"
    assert calls == [{"token_hash": "one-time-recovery-token", "type": "recovery"}]


def test_unsupported_otp_type_is_rejected():
    with pytest.raises(ValueError, match="Lien de connexion invalide"):
        auth.complete_email_magic_link(object(), "one-time-token", "unknown")
