"""Security and contract tests for the multiplatform PDF endpoints."""
from io import BytesIO
from types import SimpleNamespace

from pypdf import PdfWriter
from starlette.testclient import TestClient

import api.main as api


def valid_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def setup_user(monkeypatch):
    user = SimpleNamespace(id="user-123")
    monkeypatch.setattr(api, "_resolve_user", lambda token: user)
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    return user


def test_document_list_requires_authentication():
    response = TestClient(api.app).get("/v1/documents")
    assert response.status_code == 401


def test_document_list_returns_only_safe_owner_scoped_metadata(monkeypatch):
    user = setup_user(monkeypatch)
    captured = {}
    def listing(client, selected_user, workspace_id):
        captured.update(user=selected_user, workspace=workspace_id)
        return [
            {"name": "a" * 32 + "_rapport.pdf", "path": "user-123/professional/" + "a" * 32 + "_rapport.pdf",
             "created_at": "2026-12-01T10:00:00Z", "internal": "hidden"},
            {"name": "", "path": "invalid"},
        ]
    monkeypatch.setattr("document_storage.list_documents", listing)
    response = TestClient(api.app).get(
        "/v1/documents?workspace=professional",
        headers={"Authorization": "Bearer token"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "workspace": "professional",
        "documents": [{
            "name": "a" * 32 + "_rapport.pdf",
            "display_name": "rapport.pdf",
            "path": "user-123/professional/" + "a" * 32 + "_rapport.pdf",
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": None,
        }],
    }
    assert captured == {"user": user, "workspace": "professional"}
    assert "internal" not in response.text


def test_document_upload_requires_authentication():
    response = TestClient(api.app).post("/v1/documents", files={"file": ("doc.pdf", valid_pdf())})
    assert response.status_code == 401


def test_document_upload_reuses_existing_validation_and_user_scoped_storage(monkeypatch):
    user = setup_user(monkeypatch)
    captured = {}
    def store(client, selected_user, filename, content, workspace_id):
        captured.update(user=selected_user, filename=filename, content=content, workspace=workspace_id)
        return "user-123/professional/opaque_rapport.pdf"
    monkeypatch.setattr("document_storage.upload_document", store)
    payload = valid_pdf()
    response = TestClient(api.app).post(
        "/v1/documents?workspace=professional",
        headers={"Authorization": "Bearer token"},
        files={"file": ("rapport.pdf", payload, "application/pdf")},
    )
    assert response.status_code == 201
    assert response.json() == {
        "workspace": "professional",
        "path": "user-123/professional/opaque_rapport.pdf",
    }
    assert captured == {
        "user": user, "filename": "rapport.pdf", "content": payload, "workspace": "professional"
    }


def test_document_upload_rejects_non_pdf_using_existing_validator(monkeypatch):
    setup_user(monkeypatch)
    monkeypatch.setattr(api, "_create_user_client", lambda token: object())
    response = TestClient(api.app).post(
        "/v1/documents",
        headers={"Authorization": "Bearer token"},
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_document"


def test_document_upload_rejects_invalid_workspace_before_auth_or_storage(monkeypatch):
    monkeypatch.setattr(api, "_resolve_user", lambda token: (_ for _ in ()).throw(AssertionError("auth must not run")))
    response = TestClient(api.app).post(
        "/v1/documents?workspace=shared",
        headers={"Authorization": "Bearer token"},
        files={"file": ("doc.pdf", valid_pdf())},
    )
    assert response.status_code == 400


def test_document_download_requires_authentication():
    response = TestClient(api.app).get("/v1/documents/download?path=user-123%2Fpersonal%2Fdoc.pdf")
    assert response.status_code == 401


def test_document_download_returns_pdf_with_safe_headers(monkeypatch):
    setup_user(monkeypatch)
    payload = valid_pdf()
    captured = {}
    def read(client, user, path, workspace_id):
        captured.update(path=path, workspace=workspace_id)
        return payload
    monkeypatch.setattr("document_storage.download_document", read)
    response = TestClient(api.app).get(
        "/v1/documents/download?workspace=personal&path=user-123%2Fpersonal%2Fopaque_report.pdf",
        headers={"Authorization": "Bearer token"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "report.pdf" in response.headers["content-disposition"]
    assert response.content == payload
    assert captured == {"path": "user-123/personal/opaque_report.pdf", "workspace": "personal"}


def test_document_download_hides_foreign_and_cross_workspace_paths(monkeypatch):
    setup_user(monkeypatch)
    def reject(client, user, path, workspace_id):
        if not path.startswith("user-123/personal/") or workspace_id != "personal":
            raise (PermissionError("not owner") if not path.startswith("user-123/") else ValueError("wrong workspace"))
        return valid_pdf()
    monkeypatch.setattr("document_storage.download_document", reject)
    client = TestClient(api.app)
    headers = {"Authorization": "Bearer token"}
    foreign = client.get(
        "/v1/documents/download?path=other-user%2Fpersonal%2Fsecret.pdf", headers=headers
    )
    cross_workspace = client.get(
        "/v1/documents/download?path=user-123%2Fprofessional%2Fsecret.pdf", headers=headers
    )
    assert foreign.status_code == 404
    assert cross_workspace.status_code == 404


def test_document_endpoints_reject_missing_path_and_bad_workspace():
    client = TestClient(api.app)
    headers = {"Authorization": "Bearer token"}
    assert client.get("/v1/documents?workspace=shared", headers=headers).status_code == 400
    assert client.post("/v1/documents?workspace=shared", headers=headers).status_code == 400
    assert client.get("/v1/documents/download", headers=headers).status_code == 400
