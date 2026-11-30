"""Tests for safe Supabase configuration handling."""
import pytest
import sowia_supabase_auth as supabase_auth


def test_supabase_configuration_requires_both_values(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    assert supabase_auth.configuration_ready() is False


def test_client_fails_closed_when_not_configured(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    with pytest.raises(RuntimeError, match="pas configuré"):
        supabase_auth.create_user_client("browser-scope-placeholder-01234567890123456789")


def test_oauth_redirect_must_be_https():
    with pytest.raises(ValueError, match="HTTPS"):
        supabase_auth.github_authorization_url(object(), "http://example.com")


def test_missing_authorization_code_is_rejected():
    with pytest.raises(ValueError, match="manquant"):
        supabase_auth.complete_github_login(object(), "")


def test_oauth_url_reads_supabase_py_url_attribute():
    class Auth:
        def sign_in_with_oauth(self, _options):
            return type("OAuthResponse", (), {"url": "https://github.com/login/oauth"})()

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.github_authorization_url(
        client, "https://sowia.example"
    ) == "https://github.com/login/oauth"


def test_oauth_code_is_passed_in_supabase_pkce_payload():
    class Auth:
        def exchange_code_for_session(self, params):
            assert params == {"auth_code": "one-time-code"}
            return "exchanged"

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.complete_github_login(client, "one-time-code") == "exchanged"


def test_authenticated_user_returns_none_without_session():
    class Auth:
        def get_session(self):
            return type("SessionResponse", (), {"session": None})()

        def get_user(self):
            raise AssertionError("No session means no user lookup")

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.authenticated_user(client) is None


def test_pkce_verifier_survives_a_new_client_for_same_browser(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "oauth-test.db")
    browser_scope = "a" * 64
    first_client_storage = supabase_auth._BrowserScopedOAuthStorage(
        supabase_auth._browser_storage_id(browser_scope)
    )
    second_client_storage = supabase_auth._BrowserScopedOAuthStorage(
        supabase_auth._browser_storage_id(browser_scope)
    )
    key = "supabase.auth.token-code-verifier"

    first_client_storage.set_item(key, "one-time-pkce-verifier")

    assert second_client_storage.get_item(key) == "one-time-pkce-verifier"


def test_pkce_verifier_is_isolated_between_browsers(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "oauth-test.db")
    first_browser = supabase_auth._BrowserScopedOAuthStorage(
        supabase_auth._browser_storage_id("a" * 64)
    )
    second_browser = supabase_auth._BrowserScopedOAuthStorage(
        supabase_auth._browser_storage_id("b" * 64)
    )
    key = "supabase.auth.token-code-verifier"

    first_browser.set_item(key, "private-verifier")

    assert second_browser.get_item(key) is None


def test_pkce_verifier_can_be_removed_after_exchange(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "oauth-test.db")
    storage = supabase_auth._BrowserScopedOAuthStorage("browser-hash")
    key = "supabase.auth.token-code-verifier"
    storage.set_item(key, "one-time-verifier")

    storage.remove_item(key)

    assert storage.get_item(key) is None


def test_component_state_value_supports_mapping_state():
    state = {"browser_id": "browser-token", "storage_error": None}

    assert supabase_auth._component_state_value(state, "browser_id") == "browser-token"
    assert supabase_auth._component_state_value(state, "missing") is None


def test_component_state_value_supports_get_based_state():
    class State:
        def get(self, name):
            return {"browser_id": "browser-token"}.get(name)

    assert supabase_auth._component_state_value(State(), "browser_id") == "browser-token"


def test_component_state_value_supports_attribute_state():
    class State:
        browser_id = "browser-token"

    assert supabase_auth._component_state_value(State(), "browser_id") == "browser-token"



def test_authenticated_user_accepts_direct_supabase_session():
    expected_user = object()

    class Auth:
        def get_session(self):
            return object()

        def get_user(self):
            return type("UserResponse", (), {"user": expected_user})()

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.authenticated_user(client) is expected_user


def test_authenticated_user_accepts_session_response_wrapper():
    expected_user = object()

    class Auth:
        def get_session(self):
            return type("SessionResponse", (), {"session": object()})()

        def get_user(self):
            return type("UserResponse", (), {"user": expected_user})()

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.authenticated_user(client) is expected_user


def test_authenticated_user_accepts_direct_user_response():
    expected_user = object()

    class Auth:
        def get_session(self):
            return object()

        def get_user(self):
            return expected_user

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.authenticated_user(client) is expected_user


def test_pkce_verifier_expires_after_ten_minutes(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "oauth-ttl.db")
    now = [1000]
    monkeypatch.setattr(supabase_auth.time, "time", lambda: now[0])
    storage = supabase_auth._BrowserScopedOAuthStorage("browser-hash")
    key = "supabase.auth.token-code-verifier"

    storage.set_item(key, "short-lived-verifier")
    assert storage.get_item(key) == "short-lived-verifier"

    now[0] += supabase_auth._VERIFIER_TTL_SECONDS + 1
    assert storage.get_item(key) is None


def test_non_pkce_session_values_are_kept_in_memory_not_sqlite(monkeypatch, tmp_path):
    database = tmp_path / "oauth-memory-only.db"
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", database)
    storage = supabase_auth._BrowserScopedOAuthStorage("browser-hash")

    storage.set_item("supabase.auth.token", "session-token")

    assert storage.get_item("supabase.auth.token") == "session-token"
    assert not database.exists()


@pytest.mark.parametrize("browser_id", ["", "short", "contains spaces", "x" * 100])
def test_invalid_browser_scope_is_rejected(browser_id):
    assert supabase_auth._browser_storage_id(browser_id) is None


def test_sign_out_delegates_to_supabase_auth():
    calls = []

    class Auth:
        def sign_out(self):
            calls.append("signed-out")

    client = type("Client", (), {"auth": Auth()})()

    supabase_auth.sign_out(client)

    assert calls == ["signed-out"]


def test_browser_scope_is_hashed_before_storage_use():
    browser_id = "a" * 64

    hashed = supabase_auth._browser_storage_id(browser_id)

    assert hashed is not None
    assert hashed != browser_id
    assert len(hashed) == 64
    assert all(character in "0123456789abcdef" for character in hashed)


def test_authenticated_user_does_not_accept_session_user_without_server_validation():
    expected_user = object()

    class Auth:
        def get_session(self):
            return type(
                "SessionResponse",
                (),
                {"session": type("Session", (), {"user": expected_user})()},
            )()

        def get_user(self):
            raise RuntimeError("Supabase user validation failed")

    client = type("Client", (), {"auth": Auth()})()

    with pytest.raises(RuntimeError, match="validation failed"):
        supabase_auth.authenticated_user(client)


def test_authenticated_user_propagates_server_validation_errors():
    class Auth:
        def get_session(self):
            return object()

        def get_user(self):
            raise ConnectionError("Supabase unavailable")

    client = type("Client", (), {"auth": Auth()})()

    with pytest.raises(ConnectionError, match="unavailable"):
        supabase_auth.authenticated_user(client)

def test_email_magic_link_only_targets_existing_account_and_uses_https_redirect():
    calls = []

    class Auth:
        def sign_in_with_otp(self, options):
            calls.append(options)
            return "sent"

    client = type("Client", (), {"auth": Auth()})()
    result = supabase_auth.email_magic_link(
        client,
        "  SOWKEYS7@GMAIL.COM ",
        "https://sowia.example/",
    )

    assert result == "sent"
    assert calls == [{
        "email": "sowkeys7@gmail.com",
        "options": {
            "should_create_user": False,
            "email_redirect_to": "https://sowia.example/",
        },
    }]


@pytest.mark.parametrize("email", ["", "not-an-email", "x" * 255])
def test_email_magic_link_rejects_invalid_email(email):
    with pytest.raises(ValueError, match="Adresse e-mail invalide"):
        supabase_auth.email_magic_link(object(), email, "https://sowia.example")


def test_email_magic_link_rejects_non_https_redirect():
    with pytest.raises(ValueError, match="HTTPS"):
        supabase_auth.email_magic_link(object(), "user@example.com", "http://sowia.example")


def test_complete_email_magic_link_verifies_only_allowed_email_types():
    calls = []

    class Auth:
        def verify_otp(self, payload):
            calls.append(payload)
            return "verified"

    client = type("Client", (), {"auth": Auth()})()
    result = supabase_auth.complete_email_magic_link(
        client, "one-time-token-hash", "magiclink"
    )

    assert result == "verified"
    assert calls == [{
        "token_hash": "one-time-token-hash",
        "type": "magiclink",
    }]


@pytest.mark.parametrize("token,kind", [("", "magiclink"), ("x", "unknown"), ("x" * 4097, "magiclink")])
def test_complete_email_magic_link_rejects_invalid_or_unsupported_tokens(token, kind):
    with pytest.raises(ValueError, match="Lien de connexion invalide"):
        supabase_auth.complete_email_magic_link(object(), token, kind)



def test_password_recovery_request_uses_supabase_reset_endpoint_and_https_redirect():
    calls = []

    class Auth:
        def reset_password_for_email(self, email, options):
            calls.append((email, options))
            return "requested"

    client = type("Client", (), {"auth": Auth()})()
    result = supabase_auth.request_password_recovery(
        client, "  USER@EXAMPLE.COM ", "https://sowia.example/"
    )
    assert result == "requested"
    assert calls == [("user@example.com", {"redirect_to": "https://sowia.example/"})]


@pytest.mark.parametrize("email", ["", "invalid", "x" * 255])
def test_password_recovery_rejects_invalid_email(email):
    with pytest.raises(ValueError, match="Adresse e-mail invalide"):
        supabase_auth.request_password_recovery(object(), email, "https://sowia.example")


def test_password_recovery_rejects_non_https_redirect():
    with pytest.raises(ValueError, match="HTTPS"):
        supabase_auth.request_password_recovery(
            object(), "user@example.com", "http://sowia.example"
        )


def test_recovered_password_updates_only_through_authenticated_supabase_client():
    calls = []

    class Auth:
        def update_user(self, attributes):
            calls.append(attributes)
            return "updated"

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.update_recovered_password(client, "new-password-123") == "updated"
    assert calls == [{"password": "new-password-123"}]


@pytest.mark.parametrize("password", ["", "short", "1234567"])
def test_recovered_password_requires_eight_characters(password):
    with pytest.raises(ValueError, match="8 caractères"):
        supabase_auth.update_recovered_password(object(), password)


def test_complete_email_magic_link_accepts_recovery_token_type():
    calls = []

    class Auth:
        def verify_otp(self, payload):
            calls.append(payload)
            return "recovery-session"

    client = type("Client", (), {"auth": Auth()})()
    assert supabase_auth.complete_email_magic_link(
        client, "recovery-token-hash", "recovery"
    ) == "recovery-session"
    assert calls == [{"token_hash": "recovery-token-hash", "type": "recovery"}]


def test_complete_email_magic_link_still_rejects_unknown_token_types():
    with pytest.raises(ValueError, match="invalide"):
        supabase_auth.complete_email_magic_link(object(), "token-hash", "unknown")


def test_email_auth_storage_is_shared_by_new_clients_for_same_browser(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "auth-storage.db")
    browser_scope = supabase_auth._browser_storage_id("a" * 64)
    first_tab = supabase_auth._BrowserScopedEmailAuthStorage(browser_scope)
    second_tab = supabase_auth._BrowserScopedEmailAuthStorage(browser_scope)

    first_tab.set_item("supabase.auth.token", '{"access_token":"access","refresh_token":"refresh"}')

    assert second_tab.get_item("supabase.auth.token") == '{"access_token":"access","refresh_token":"refresh"}'


def test_email_auth_storage_is_isolated_between_browser_profiles(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "auth-storage.db")
    first_tab = supabase_auth._BrowserScopedEmailAuthStorage(
        supabase_auth._browser_storage_id("a" * 64)
    )
    second_tab = supabase_auth._BrowserScopedEmailAuthStorage(
        supabase_auth._browser_storage_id("b" * 64)
    )
    first_tab.set_item("supabase.auth.token", "private-session")

    assert second_tab.get_item("supabase.auth.token") is None


def test_email_auth_storage_removes_shared_session_on_signout(monkeypatch, tmp_path):
    monkeypatch.setattr(supabase_auth, "_OAUTH_DB", tmp_path / "auth-storage.db")
    browser_scope = supabase_auth._browser_storage_id("a" * 64)
    first_tab = supabase_auth._BrowserScopedEmailAuthStorage(browser_scope)
    second_tab = supabase_auth._BrowserScopedEmailAuthStorage(browser_scope)
    first_tab.set_item("supabase.auth.token", "private-session")

    second_tab.remove_item("supabase.auth.token")

    assert first_tab.get_item("supabase.auth.token") is None
