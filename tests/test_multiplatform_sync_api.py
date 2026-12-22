from types import SimpleNamespace

from starlette.testclient import TestClient

import api.main as api


def auth(monkeypatch):
    user = SimpleNamespace(id="user-123")
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    return user


def test_memory_list_requires_auth():
    assert TestClient(api.app).get("/v1/memories").status_code == 401


def test_memory_list_is_scoped_and_allowlisted(monkeypatch):
    user = auth(monkeypatch)
    captured = {}
    def listing(client, selected_user, workspace_id):
        captured.update(user=selected_user, workspace=workspace_id)
        return [{"id": 8, "content": "Préférence de travail", "created_at": "2026-12-22T09:00:00Z",
                 "project_id": 12, "internal": "private"}]
    monkeypatch.setattr("cloud_storage.list_memories", listing)
    response = TestClient(api.app).get(
        "/v1/memories?workspace=professional", headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200
    assert response.json() == {"workspace": "professional", "memories": [{
        "id": 8, "content": "Préférence de travail", "created_at": "2026-12-22T09:00:00Z", "project_id": 12
    }]}
    assert captured == {"user": user, "workspace": "professional"}
    assert "internal" not in response.text


def test_memory_create_validates_and_uses_existing_owner_scoped_storage(monkeypatch):
    user = auth(monkeypatch)
    captured = {}
    def add(client, selected_user, content, workspace_id, project_id):
        captured.update(user=selected_user, content=content, workspace=workspace_id, project_id=project_id)
        return [{"id": 44, "content": content, "created_at": "2026-12-22T09:00:00Z", "project_id": project_id}]
    monkeypatch.setattr("cloud_storage.add_memory", add)
    response = TestClient(api.app).post(
        "/v1/memories?workspace=professional",
        headers={"Authorization": "Bearer token"},
        json={"content": "Mon contexte", "project_id": 12},
    )
    assert response.status_code == 201
    assert response.json()["memory"]["id"] == 44
    assert captured == {"user": user, "content": "Mon contexte", "workspace": "professional", "project_id": 12}


def test_memory_create_rejects_invalid_input_without_leaking(monkeypatch):
    auth(monkeypatch)
    monkeypatch.setattr("cloud_storage.add_memory", lambda *a, **k: (_ for _ in ()).throw(ValueError("Contenu trop long")))
    response = TestClient(api.app).post(
        "/v1/memories", headers={"Authorization": "Bearer token"}, json={"content": ""}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_memory"


def test_memory_delete_is_authenticated_and_workspace_scoped(monkeypatch):
    user = auth(monkeypatch)
    captured = {}
    def delete(client, selected_user, memory_id, workspace_id):
        captured.update(user=selected_user, id=memory_id, workspace=workspace_id)
        return SimpleNamespace(data=[{"id": memory_id}])
    monkeypatch.setattr("cloud_storage.delete_memory", delete)
    response = TestClient(api.app).delete(
        "/v1/memories/44?workspace=professional", headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200 and response.json()["deleted"] is True
    assert captured == {"user": user, "id": "44", "workspace": "professional"}


def test_projects_are_authenticated_bounded_and_allowlisted(monkeypatch):
    user = auth(monkeypatch)
    captured = {}
    def listing(client, selected_user, limit):
        captured.update(user=selected_user, limit=limit)
        return [{"id": "p1", "owner_id": "user-123", "title": "Projet A", "status": "active",
                 "private_admin_field": "hidden"}]
    monkeypatch.setattr("cloud_storage.list_global_projects", listing)
    response = TestClient(api.app).get(
        "/v1/projects?limit=999", headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200
    assert response.json()["projects"][0] == {
        "id": "p1", "owner_id": "user-123", "title": "Projet A", "objective": None,
        "country": None, "target_date": None, "success_metric": None, "description": None,
        "status": "active", "created_at": None, "updated_at": None,
    }
    assert captured == {"user": user, "limit": 100}
    assert "private_admin_field" not in response.text


def test_memory_and_project_endpoints_reject_bad_workspace_or_auth():
    client = TestClient(api.app)
    headers = {"Authorization": "Bearer token"}
    assert client.get("/v1/memories?workspace=shared", headers=headers).status_code == 400
    assert client.post("/v1/memories?workspace=shared", headers=headers, json={"content": "x"}).status_code == 400
    # The CI environment intentionally has no Supabase credentials; a syntactically\n    # valid bearer token therefore reaches the configuration guard and returns 503.\n    assert client.delete("/v1/memories/1", headers=headers).status_code == 503
    assert client.get("/v1/projects").status_code == 401



def test_memory_create_fails_closed_when_insert_is_not_confirmed(monkeypatch):
    auth(monkeypatch)
    monkeypatch.setattr("cloud_storage.add_memory", lambda *a, **k: None)
    response = TestClient(api.app).post(
        "/v1/memories", headers={"Authorization": "Bearer token"}, json={"content": "Note"}
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "memory_save_unconfirmed"


def test_memory_delete_returns_not_found_when_no_owned_row_was_deleted(monkeypatch):
    auth(monkeypatch)
    monkeypatch.setattr("cloud_storage.delete_memory", lambda *a, **k: SimpleNamespace(data=[]))
    response = TestClient(api.app).delete(
        "/v1/memories/404", headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "memory_not_found"
