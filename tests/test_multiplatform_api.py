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
    monkeypatch.setattr(api, "_resolve_user", lambda token: SimpleNamespace(id="user-123", email="person@example.test"))
    response = TestClient(api.app).get("/v1/me", headers={"Authorization": "Bearer valid-token"})
    assert response.status_code == 200
    assert response.json() == {"user": {"id": "user-123", "email": "person@example.test"}}
    assert "access_token" not in response.text and "refresh_token" not in response.text


def test_me_rejects_invalid_token_without_leaking_provider_error(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(RuntimeError("private provider details")))
    response = TestClient(api.app).get("/v1/me", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 503
    assert "private provider" not in response.text


def test_me_does_not_accept_non_bearer_authorization(monkeypatch):
    called = []
    monkeypatch.setattr(api, "_resolve_user", lambda token: called.append(token))
    response = TestClient(api.app).get("/v1/me", headers={"Authorization": "Basic abc"})
    assert response.status_code == 401 and called == []


def test_supabase_client_forwards_user_jwt_to_postgrest_and_storage(monkeypatch):
    captured = {}
    class Auth:
        def get_user(self, token):
            captured["validated_token"] = token
            return SimpleNamespace(user=SimpleNamespace(id="validated-user", email="safe@example.test"))
    class Postgrest:
        def auth(self, token):
            captured["postgrest_token"] = token
    class Options:
        headers = {"Authorization": "Bearer public-anon-key"}
    class Client:
        auth = Auth()
        postgrest = Postgrest()
        options = Options()
    def fake_create_client(url, key):
        captured.update(url=url, key=key)
        return Client()
    monkeypatch.setattr(api, "_supabase_credentials", lambda: ("https://project.supabase.co", "public-anon-key"))
    monkeypatch.setattr("supabase.create_client", fake_create_client)
    client = api._create_user_client("user-session-jwt")
    user = client.auth.get_user("user-session-jwt").user
    assert user.id == "validated-user"
    assert captured["url"] == "https://project.supabase.co"
    assert captured["key"] == "public-anon-key"
    assert captured["postgrest_token"] == "user-session-jwt"
    assert client.options.headers["Authorization"] == "Bearer user-session-jwt"
    assert "service_role" not in captured["key"]


def test_conversations_requires_bearer_token():
    response = TestClient(api.app).get("/v1/conversations")
    assert response.status_code == 401


def test_conversations_lists_only_safe_fields_for_selected_workspace(monkeypatch):
    user, calls = SimpleNamespace(id="validated-user", email="private@example.test"), {}
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: calls.setdefault("token", token) or object())
    def list_rows(client, selected_user, workspace_id, limit):
        calls.update(user=selected_user, workspace=workspace_id, limit=limit)
        return [{"session_id":"session-1","title":"Mon dossier","created_at":"2026-12-01T10:00:00Z","updated_at":"2026-12-02T10:00:00Z","internal_secret":"hidden"}]
    monkeypatch.setattr("cloud_storage.list_conversations", list_rows)
    response = TestClient(api.app).get("/v1/conversations?workspace=professional&limit=20", headers={"Authorization":"Bearer valid-token"})
    assert response.status_code == 200
    assert response.json()["conversations"][0] == {"session_id":"session-1","title":"Mon dossier","created_at":"2026-12-01T10:00:00Z","updated_at":"2026-12-02T10:00:00Z"}
    assert calls["token"] == "valid-token" and calls["user"] is user
    assert calls["workspace"] == "professional" and calls["limit"] == 20
    assert "internal_secret" not in response.text


def test_conversations_rejects_invalid_workspace_and_limit_before_database(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(AssertionError()))
    client, headers = TestClient(api.app), {"Authorization":"Bearer valid-token"}
    assert client.get("/v1/conversations?workspace=shared",headers=headers).status_code == 400
    assert client.get("/v1/conversations?limit=abc",headers=headers).status_code == 400


def test_conversations_clamps_limit_and_hides_database_errors(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: SimpleNamespace(id="user-123"))
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    captured = {}
    def fail(_client, _user, workspace_id, limit):
        captured.update(workspace=workspace_id,limit=limit)
        raise RuntimeError("database secret details")
    monkeypatch.setattr("cloud_storage.list_conversations", fail)
    response = TestClient(api.app).get("/v1/conversations?limit=99999",headers={"Authorization":"Bearer valid-token"})
    assert response.status_code == 503 and "database secret" not in response.text
    assert captured == {"workspace":"personal","limit":100}


def test_conversation_messages_require_bearer_token():
    assert TestClient(api.app).get("/v1/conversations/session-1/messages").status_code == 401


def test_conversation_messages_return_only_owner_scoped_history(monkeypatch):
    user, captured = SimpleNamespace(id="verified-user"), {}
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: captured.setdefault("token",token) or object())
    def get_rows(client, selected_user, session_id, limit, workspace_id):
        captured.update(user=selected_user,session_id=session_id,limit=limit,workspace=workspace_id)
        return [{"role":"user","content":"Bonjour","private":"hidden"},{"role":"assistant","content":"Bonjour !"},{"role":"system","content":"omit"}]
    monkeypatch.setattr("cloud_storage.get_history", get_rows)
    response = TestClient(api.app).get("/v1/conversations/session-abc/messages?workspace=professional&limit=12",headers={"Authorization":"Bearer access-token"})
    assert response.status_code == 200
    assert response.json()["messages"] == [{"role":"user","content":"Bonjour"},{"role":"assistant","content":"Bonjour !"}]
    assert captured["user"] is user and captured["session_id"] == "session-abc"
    assert captured["workspace"] == "professional" and captured["limit"] == 12
    assert "private" not in response.text


def test_conversation_messages_validate_workspace_limit_and_session(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(AssertionError()))
    client, headers = TestClient(api.app), {"Authorization":"Bearer valid-token"}
    assert client.get("/v1/conversations/session-1/messages?workspace=shared",headers=headers).status_code == 400
    assert client.get("/v1/conversations/session-1/messages?limit=nope",headers=headers).status_code == 400
    assert client.get("/v1/conversations/%20/messages",headers=headers).status_code == 400


def test_conversation_messages_hide_foreign_or_missing_history_errors(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: SimpleNamespace(id="verified-user"))
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    monkeypatch.setattr("cloud_storage.get_history", lambda *a,**k: (_ for _ in ()).throw(PermissionError("private details")))
    response = TestClient(api.app).get("/v1/conversations/session-foreign/messages",headers={"Authorization":"Bearer valid-token"})
    assert response.status_code == 404 and "private details" not in response.text
