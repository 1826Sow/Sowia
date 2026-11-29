"""Regression tests for direct browser-to-Supabase PDF uploads."""
from io import BytesIO
from types import SimpleNamespace

import pytest
from pypdf import PdfWriter

import direct_pdf_upload as uploader


def valid_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


class FakeStreamlit:
    def __init__(self):
        self.session_state = {}
        self.messages = []

    def error(self, message):
        self.messages.append(("error", message))

    def success(self, message):
        self.messages.append(("success", message))


class FakeBucket:
    def __init__(self, payload=None, signed_url=None):
        self.payload = valid_pdf() if payload is None else payload
        self.signed_url = signed_url or (
            "https://project.supabase.co/storage/v1/object/upload/sign/"
            "sowia-files/user-123/personal/test.pdf?token=short-lived"
        )
        self.created_paths = []
        self.downloaded_paths = []
        self.removed_paths = []

    def create_signed_upload_url(self, path):
        self.created_paths.append(path)
        self.signed_url = (
            "https://project.supabase.co/storage/v1/object/upload/sign/"
            + "sowia-files/"
            + path
            + "?token=short-lived"
        )
        return {"token": "short-lived", "signed_url": self.signed_url}

    def download(self, path):
        self.downloaded_paths.append(path)
        return self.payload

    def remove(self, paths):
        self.removed_paths.extend(paths)
        return paths


class FakeStorage:
    def __init__(self, bucket=None):
        self.bucket = bucket or FakeBucket()

    def from_(self, name):
        assert name == uploader.BUCKET_NAME
        return self.bucket


class FakeClient:
    def __init__(self, bucket=None):
        self.storage = FakeStorage(bucket)


class FakeUser:
    id = "user-123"


def install_fakes(monkeypatch, *, component_result=None, bucket=None):
    fake_st = FakeStreamlit()
    fake_client = FakeClient(bucket)
    calls = []

    def fake_component(**kwargs):
        calls.append(kwargs)
        return component_result or SimpleNamespace(uploaded=None, failed=None)

    monkeypatch.setattr(uploader, "st", fake_st)
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)
    monkeypatch.setattr(
        uploader, "_supabase_project_url", lambda: "https://project.supabase.co"
    )
    monkeypatch.setattr(
        uploader, "_supabase_public_key", lambda: "sb_publishable_public_test"
    )
    return fake_st, fake_client, calls


def test_component_receives_only_signed_capability_and_public_key(monkeypatch):
    fake_st, client, calls = install_fakes(monkeypatch)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), "personal", key="test_upload"
    )

    assert result.uploaded is False
    data = calls[0]["data"]
    assert callable(calls[0]["on_uploaded_change"])
    assert callable(calls[0]["on_failed_change"])
    assert data["signed_url"].startswith("https://project.supabase.co/storage/")
    assert data["public_key"] == "sb_publishable_public_test"
    assert data["path"].startswith("user-123/personal/")
    assert data["max_bytes"] == 10 * 1024 * 1024
    assert "payload" not in data
    assert client.storage.bucket.created_paths == [data["path"]]


def test_browser_success_is_verified_and_returned_to_laboratory(monkeypatch):
    bucket = FakeBucket(payload=valid_pdf())
    fake_st, client, calls = install_fakes(
        monkeypatch,
        component_result=SimpleNamespace(
            uploaded={
                "path": "user-123/personal/analyse_test.pdf",
                "name": "attestation.pdf",
                "size": 1234,
                "request_id": "request-123",
            },
            failed=None,
        ),
        bucket=bucket,
    )
    # Pin the path/request ID to the server-created signed upload state.
    def fake_component(**kwargs):
        calls.append(kwargs)
        state = fake_st.session_state["test_upload_signed_upload"]
        return SimpleNamespace(
            uploaded={
                "path": state["path"],
                "name": "attestation.pdf",
                "size": 1234,
                "request_id": state["request_id"],
            },
            failed=None,
        )
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), "personal", key="test_upload"
    )

    assert result.uploaded is True
    assert result.file_name == "attestation.pdf"
    assert result.file_size == len(bucket.payload)
    assert result.content == bucket.payload
    assert result.file_path.startswith("user-123/personal/")
    assert bucket.downloaded_paths == [result.file_path]
    assert "test_upload_signed_upload" not in fake_st.session_state
    assert calls[0]["data"]["path"] == result.file_path


def test_signed_upload_state_is_reused_between_streamlit_reruns(monkeypatch):
    fake_st, client, calls = install_fakes(monkeypatch)

    uploader.render_direct_pdf_upload(client, FakeUser(), key="test_upload")
    first_path = fake_st.session_state["test_upload_signed_upload"]["path"]
    uploader.render_direct_pdf_upload(client, FakeUser(), key="test_upload")

    assert client.storage.bucket.created_paths == [first_path]
    assert calls[0]["data"]["path"] == calls[1]["data"]["path"]


def test_expired_signed_upload_state_is_replaced(monkeypatch):
    fake_st, client, calls = install_fakes(monkeypatch)
    fake_st.session_state["test_upload_signed_upload"] = {
        "path": "user-123/personal/expired.pdf",
        "token": "expired",
        "signed_url": "https://project.supabase.co/storage/v1/object/upload/sign/sowia-files/expired?token=expired",
        "expires_at": 1,
        "request_id": "expired-request",
    }

    uploader.render_direct_pdf_upload(client, FakeUser(), key="test_upload")

    assert client.storage.bucket.created_paths
    assert fake_st.session_state["test_upload_signed_upload"]["path"] != "user-123/personal/expired.pdf"
    assert calls[0]["data"]["path"] == fake_st.session_state["test_upload_signed_upload"]["path"]


def test_browser_failure_is_reported_and_signed_state_is_cleared(monkeypatch):
    fake_st, client, _calls = install_fakes(
        monkeypatch,
        component_result=SimpleNamespace(
            uploaded=None,
            failed={"error": "Storage unavailable", "request_id": "request-123"},
        ),
    )
    def fake_component(**kwargs):
        state = fake_st.session_state["test_upload_signed_upload"]
        return SimpleNamespace(
            uploaded=None,
            failed={"error": "Storage unavailable", "request_id": state["request_id"]},
        )
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), key="test_upload"
    )

    assert result.uploaded is False
    assert "Storage unavailable" in result.upload_error
    assert "test_upload_signed_upload" not in fake_st.session_state


def test_upload_confirmation_cannot_change_server_owned_path(monkeypatch):
    fake_st, client, _calls = install_fakes(monkeypatch)

    def fake_component(**kwargs):
        state = fake_st.session_state["test_upload_signed_upload"]
        return SimpleNamespace(
            uploaded={
                "path": "other-user/personal/private.pdf",
                "name": "document.pdf",
                "request_id": state["request_id"],
            },
            failed=None,
        )
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), key="test_upload"
    )

    assert result.uploaded is False
    assert "ne correspond pas" in result.upload_error
    assert client.storage.bucket.downloaded_paths == []


def test_server_rejects_non_pdf_payload_and_removes_temporary_object(monkeypatch):
    bucket = FakeBucket(payload=b"%PDF-1.7 but not a valid PDF structure")
    fake_st, client, _calls = install_fakes(monkeypatch, bucket=bucket)

    def fake_component(**kwargs):
        state = fake_st.session_state["test_upload_signed_upload"]
        return SimpleNamespace(
            uploaded={
                "path": state["path"],
                "name": "broken.pdf",
                "request_id": state["request_id"],
            },
            failed=None,
        )
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), key="test_upload"
    )

    assert result.uploaded is False
    assert "vérification" in result.upload_error
    assert bucket.removed_paths == [bucket.downloaded_paths[0]]


def test_server_rejects_payload_over_ten_mib(monkeypatch):
    bucket = FakeBucket(payload=valid_pdf() + b"x" * uploader.MAX_PDF_BYTES)
    fake_st, client, _calls = install_fakes(monkeypatch, bucket=bucket)

    def fake_component(**kwargs):
        state = fake_st.session_state["test_upload_signed_upload"]
        return SimpleNamespace(
            uploaded={
                "path": state["path"],
                "name": "too-large.pdf",
                "request_id": state["request_id"],
            },
            failed=None,
        )
    monkeypatch.setattr(uploader, "_pdf_upload_component", fake_component)

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), key="test_upload"
    )

    assert result.uploaded is False
    assert "10 Mo" in result.upload_error
    assert bucket.removed_paths == [bucket.downloaded_paths[0]]


def test_signed_url_must_belong_to_configured_supabase_project(monkeypatch):
    fake_st, client, _calls = install_fakes(monkeypatch)
    client.storage.bucket.create_signed_upload_url = lambda _path: {
        "token": "short-lived",
        "signed_url": (
            "https://attacker.example/storage/v1/object/upload/sign/"
            "sowia-files/user-123/personal/test.pdf?token=stolen"
        ),
    }

    result = uploader.render_direct_pdf_upload(
        client, FakeUser(), key="test_upload"
    )

    assert result.uploaded is False
    assert "non conforme" in result.upload_error
    assert fake_st.session_state.get("test_upload_signed_upload") is None


def test_browser_component_streams_file_body_without_sending_bytes_to_python():
    assert 'method: "PUT"' in uploader._COMPONENT_JS
    assert "body: file" in uploader._COMPONENT_JS
    assert 'setStateValue("uploaded"' in uploader._COMPONENT_JS
    assert "arrayBuffer()" in uploader._COMPONENT_JS
    assert 'setStateValue("failed"' in uploader._COMPONENT_JS


def test_create_signed_pdf_upload_compatibility_helper_returns_path_and_token(monkeypatch):
    _fake_st, client, _calls = install_fakes(monkeypatch)

    path, token = uploader.create_signed_pdf_upload(client, FakeUser(), "professional")

    assert path.startswith("user-123/professional/")
    assert token == "short-lived"


def test_invalid_workspace_is_rejected_before_signed_url_creation(monkeypatch):
    _fake_st, client, _calls = install_fakes(monkeypatch)

    with pytest.raises(ValueError, match="Espace de travail invalide"):
        uploader.render_direct_pdf_upload(client, FakeUser(), "shared")

    assert client.storage.bucket.created_paths == []
