from types import SimpleNamespace

from starlette.testclient import TestClient

import api.main as api


def test_health_is_public_and_minimal():
    response = TestClient(api.app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "sowia-api", "version": "v1"}


def test_me_requires_bearer_token():
    response = TestClient(api.app).get("/v1/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_me_returns_only_validated_user_identity(monkeypatch):
    monkeypatch.setattr(
        api, "_resolve_user",
        lambda token: SimpleNamespace(id="user-123", email="person@example.test")
        if token == "valid-token" else (_ for _ in ()).throw(PermissionError()),
    )
    response = TestClient(api.app).get(
        "/v1/me", headers={"Authorization": "Bearer valid-token"}
    )
    assert response.status_code == 200
    assert response.json() == {
        "user": {"id": "user-123", "email": "person@example.test"}
    }
    assert "access_token" not in response.text
    assert "refresh_token" not in response.text


def test_me_rejects_invalid_token_without_leaking_provider_error(monkeypatch):
    def reject(_token):
        raise RuntimeError("provider internals and secrets must not leak")
    monkeypatch.setattr(api, "_resolve_user", reject)
    response = TestClient(api.app).get(
        "/v1/me", headers={"Authorization": "Bearer invalid"}
    )
    assert response.status_code == 503
    assert "provider internals" not in response.text


def test_me_does_not_accept_non_bearer_authorization(monkeypatch):
    called = []
    monkeypatch.setattr(api, "_resolve_user", lambda token: called.append(token))
    response = TestClient(api.app).get(
        "/v1/me", headers={"Authorization": "Basic abc"}
    )
    assert response.status_code == 401
    assert called == []


def test_supabase_validation_uses_public_key_and_forwards_bearer_to_postgrest(monkeypatch):
    captured = {}

    class Auth:
        def get_user(self, token):
            captured["validated_token"] = token
            return SimpleNamespace(user=SimpleNamespace(id="validated-user", email="safe@example.test"))

    class Postgrest:
        def auth(self, token):
            captured["rls_token"] = token

    class Client:
        auth = Auth()
        postgrest = Postgrest()

    def fake_create_client(url, key):
        captured["url"] = url
        captured["key"] = key
        return Client()

    monkeypatch.setattr(api, "_supabase_credentials", lambda: ("https://project.supabase.co", "public-anon-key"))
    monkeypatch.setattr("supabase.create_client", fake_create_client)

    user = api._resolve_user("supabase-access-token")

    assert user.id == "validated-user"
    assert captured == {
        "url": "https://project.supabase.co",
        "key": "public-anon-key",
        "validated_token": "supabase-access-token",
        "rls_token": "supabase-access-token",
    }
    assert "service_role" not in captured["key"]


def test_conversations_requires_bearer_token():
    response = TestClient(api.app).get("/v1/conversations")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_conversations_lists_only_safe_fields_for_selected_workspace(monkeypatch):
    user = SimpleNamespace(id="validated-user", email="private@example.test")
    calls = {}
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: calls.setdefault("token", token) or object())

    def list_rows(client, selected_user, workspace_id, limit):
        calls.update({"user": selected_user, "workspace": workspace_id, "limit": limit})
        return [{
            "session_id": "session-1",
            "title": "Mon dossier",
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": "2026-12-02T10:00:00Z",
            "internal_secret": "must-not-leak",
        }]

    monkeypatch.setattr("cloud_storage.list_conversations", list_rows)
    response = TestClient(api.app).get(
        "/v1/conversations?workspace=professional&limit=20",
        headers={"Authorization": "Bearer valid-token"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "workspace": "professional",
        "conversations": [{
            "session_id": "session-1",
            "title": "Mon dossier",
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": "2026-12-02T10:00:00Z",
        }],
    }
    assert calls["token"] == "valid-token"
    assert calls["user"] is user
    assert calls["workspace"] == "professional"
    assert calls["limit"] == 20
    assert "internal_secret" not in response.text
    assert "private@example.test" not in response.text


def test_conversations_rejects_invalid_workspace_and_limit_before_database(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(AssertionError("auth should not run")))
    client = TestClient(api.app)
    headers = {"Authorization": "Bearer valid-token"}

    bad_workspace = client.get("/v1/conversations?workspace=shared", headers=headers)
    bad_limit = client.get("/v1/conversations?limit=abc", headers=headers)

    assert bad_workspace.status_code == 400
    assert bad_workspace.json()["error"]["code"] == "invalid_workspace"
    assert bad_limit.status_code == 400
    assert bad_limit.json()["error"]["code"] == "invalid_limit"


def test_conversations_clamps_limit_and_hides_database_errors(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: SimpleNamespace(id="user-123"))
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    captured = {}

    def fail(_client, _user, workspace_id, limit):
        captured.update({"workspace": workspace_id, "limit": limit})
        raise RuntimeError("database schema and secret details")

    monkeypatch.setattr("cloud_storage.list_conversations", fail)
    response = TestClient(api.app).get(
        "/v1/conversations?limit=99999",
        headers={"Authorization": "Bearer valid-token"},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_not_configured"
    assert "database schema" not in response.text
    assert captured == {"workspace": "personal", "limit": 100}


def test_conversation_messages_require_bearer_token():
    response = TestClient(api.app).get("/v1/conversations/session-1/messages")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_conversation_messages_return_only_owner_scoped_history(monkeypatch):
    user = SimpleNamespace(id="verified-user")
    captured = {}
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: captured.setdefault("token", token) or object())

    def get_rows(client, selected_user, session_id, limit, workspace_id):
        captured.update({
            "user": selected_user, "session_id": session_id,
            "limit": limit, "workspace": workspace_id,
        })
        return [
            {"role": "user", "content": "Bonjour", "user_id": "must-not-leak"},
            {"role": "assistant", "content": "Bonjour, comment aider ?", "internal": "hidden"},
            {"role": "system", "content": "not a public role"},
            {"role": "assistant", "content": 123},
        ]

    monkeypatch.setattr("cloud_storage.get_history", get_rows)
    response = TestClient(api.app).get(
        "/v1/conversations/session-abc/messages?workspace=professional&limit=12",
        headers={"Authorization": "Bearer access-token"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "session_id": "session-abc",
        "workspace": "professional",
        "messages": [
            {"role": "user", "content": "Bonjour"},
            {"role": "assistant", "content": "Bonjour, comment aider ?"},
        ],
    }
    assert captured["token"] == "access-token"
    assert captured["user"] is user
    assert captured["session_id"] == "session-abc"
    assert captured["limit"] == 12
    assert captured["workspace"] == "professional"
    assert "must-not-leak" not in response.text
    assert "hidden" not in response.text


def test_conversation_messages_validate_workspace_limit_and_session(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(AssertionError("auth should not run")))
    client = TestClient(api.app)
    headers = {"Authorization": "Bearer valid-token"}

    invalid_workspace = client.get(
        "/v1/conversations/session-1/messages?workspace=shared", headers=headers
    )
    invalid_limit = client.get(
        "/v1/conversations/session-1/messages?limit=nope", headers=headers
    )
    invalid_session = client.get(
        "/v1/conversations/%20/messages", headers=headers
    )

    assert invalid_workspace.status_code == 400
    assert invalid_workspace.json()["error"]["code"] == "invalid_workspace"
    assert invalid_limit.status_code == 400
    assert invalid_limit.json()["error"]["code"] == "invalid_limit"
    assert invalid_session.status_code == 400
    assert invalid_session.json()["error"]["code"] == "invalid_conversation"


def test_conversation_messages_hide_foreign_or_missing_history_errors(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: SimpleNamespace(id="verified-user"))
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())

    def fail(*args, **kwargs):
        raise PermissionError("foreign user or private schema details")

    monkeypatch.setattr("cloud_storage.get_history", fail)
    response = TestClient(api.app).get(
        "/v1/conversations/session-foreign/messages",
        headers={"Authorization": "Bearer valid-token"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "history_unavailable"
    assert "private schema" not in response.text
