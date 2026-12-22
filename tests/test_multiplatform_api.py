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

def test_supabase_validation_uses_only_the_public_key_and_passes_bearer_token(monkeypatch):
    captured = {}
    class Auth:
        def get_user(self, token):
            captured["token"] = token
            return SimpleNamespace(user=SimpleNamespace(id="validated-user", email="safe@example.test"))
    class Client:
        auth = Auth()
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
        "token": "supabase-access-token",
    }
    assert "service_role" not in captured["key"]

