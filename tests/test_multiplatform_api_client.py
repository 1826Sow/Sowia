"""Tests for the authenticated multiplatform API client."""
from types import SimpleNamespace

import pytest

from api import client


class FakeResponse:
    def __init__(self, payload=None, status_code=200, content=b""):
        self._payload = payload or {}
        self.status_code = status_code
        self.content = content
        self.ok = 200 <= status_code < 300

    def json(self):
        return self._payload


class FakeSupabase:
    def __init__(self, token="user-access-token"):
        self.auth = SimpleNamespace(
            get_session=lambda: SimpleNamespace(
                session=SimpleNamespace(access_token=token)
            )
        )


def test_api_url_is_explicit_or_scoped_to_the_preview(monkeypatch):
    monkeypatch.delenv("SOWIA_MULTIPLATFORM_API_URL", raising=False)
    monkeypatch.setenv("SOWIA_PUBLIC_URL", client._PREVIEW_APP_URL)
    assert client.api_base_url() == client._PREVIEW_API_URL
    monkeypatch.setenv("SOWIA_PUBLIC_URL", "https://fm5aczcvvj5jgkhpxwqtcr.streamlit.app")
    assert client.api_base_url() == ""
    monkeypatch.setenv("SOWIA_MULTIPLATFORM_API_URL", "https://api.example.test/")
    assert client.api_base_url() == "https://api.example.test"


def test_api_requests_forward_only_the_authenticated_user_token(monkeypatch):
    monkeypatch.setenv("SOWIA_MULTIPLATFORM_API_URL", "https://api.example.test")
    captured = {}

    def fake_request(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        return FakeResponse({"conversations": [{"session_id": "s1"}]})

    monkeypatch.setattr(client.requests, "request", fake_request)
    rows = client.list_conversations(FakeSupabase(), "personal", 20)
    assert rows == [{"session_id": "s1"}]
    assert captured["url"] == "https://api.example.test/v1/conversations"
    assert captured["headers"]["Authorization"] == "Bearer user-access-token"
    assert captured["params"] == {"workspace": "personal", "limit": 20}
    assert "service_role" not in captured["headers"]["Authorization"]


def test_api_identity_must_match_the_active_supabase_user(monkeypatch):
    monkeypatch.setenv("SOWIA_MULTIPLATFORM_API_URL", "https://api.example.test")
    monkeypatch.setattr(
        client.requests, "request",
        lambda *args, **kwargs: FakeResponse({"user": {"id": "user-123"}}),
    )
    assert client.verify_identity(FakeSupabase(), "user-123") is True
    with pytest.raises(client.MultiplatformAPIError):
        client.verify_identity(FakeSupabase(), "another-user")


def test_api_errors_are_sanitized_and_do_not_leak_tokens(monkeypatch):
    monkeypatch.setenv("SOWIA_MULTIPLATFORM_API_URL", "https://api.example.test")
    monkeypatch.setattr(
        client.requests, "request",
        lambda *args, **kwargs: FakeResponse(status_code=401),
    )
    with pytest.raises(client.MultiplatformAPIError) as error:
        client.list_memories(FakeSupabase("secret-token-never-log"), "personal")
    assert "secret-token-never-log" not in str(error.value)
    assert "401" in str(error.value)


def test_api_document_download_returns_raw_pdf_bytes(monkeypatch):
    monkeypatch.setenv("SOWIA_MULTIPLATFORM_API_URL", "https://api.example.test")
    monkeypatch.setattr(
        client.requests, "request",
        lambda *args, **kwargs: FakeResponse(content=b"%PDF-1.7"),
    )
    assert client.download_document(FakeSupabase(), "user/personal/file.pdf") == b"%PDF-1.7"


def test_streamlit_uses_api_adapter_for_shared_data_with_supabase_fallback():
    from pathlib import Path
    app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "def _multiplatform_api_call" in app_source
    assert "api.get_history(" in app_source
    assert "api.list_memories(" in app_source
    assert "api.add_memory(" in app_source
    assert "api.delete_memory(" in app_source
    assert "api.list_conversations(" in app_source
    assert "api.list_documents(" in app_source
    assert "api.download_document(" in app_source
    assert "api.list_projects(" in app_source
    assert "temporary API outage" in app_source or "temporary API outage" in app_source.lower() or "temporary API outage" in app_source
