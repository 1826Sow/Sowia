"""Authenticated client for the isolated SOW IA multiplatform API.

The API is enabled explicitly with SOWIA_MULTIPLATFORM_API_URL. The feature
preview has a safe URL fallback only when SOWIA_PUBLIC_URL matches its own
preview hostname; production deployments never inherit the preview endpoint.
"""
from __future__ import annotations

import os
from io import BytesIO
from urllib.parse import quote

import requests


_PREVIEW_APP_URL = "https://sowia-multiplatform-3pgv.onrender.com"
_PREVIEW_API_URL = "https://sowia-multiplatform-api-zg0p.onrender.com"
_TIMEOUT = (3.05, 12)


class MultiplatformAPIError(RuntimeError):
    """Sanitized API failure; never includes bearer tokens or response bodies."""


def api_base_url() -> str:
    configured = str(os.getenv("SOWIA_MULTIPLATFORM_API_URL", "") or "").strip()
    if configured:
        return configured.rstrip("/")
    public_url = str(os.getenv("SOWIA_PUBLIC_URL", "") or "").strip().rstrip("/")
    if public_url == _PREVIEW_APP_URL:
        return _PREVIEW_API_URL
    return ""


def is_enabled() -> bool:
    return bool(api_base_url())


def _access_token(supabase_client) -> str:
    if supabase_client is None:
        raise MultiplatformAPIError("Session SOW IA indisponible.")
    try:
        response = supabase_client.auth.get_session()
        session = getattr(response, "session", response)
        token = str(getattr(session, "access_token", "") or "").strip()
    except Exception as exc:
        raise MultiplatformAPIError("Impossible de lire la session SOW IA.") from exc
    if not token:
        raise MultiplatformAPIError("Session SOW IA expirée ou absente.")
    return token


def _request(supabase_client, method: str, path: str, *, params=None, payload=None, files=None, raw=False):
    base = api_base_url()
    if not base:
        raise MultiplatformAPIError("API multiplateforme non configurée.")
    headers = {"Authorization": f"Bearer {_access_token(supabase_client)}"}
    if files is None:
        headers["Accept"] = "application/json"
    try:
        response = requests.request(
            method, base + path, headers=headers, params=params,
            json=payload, files=files, timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise MultiplatformAPIError("API multiplateforme temporairement indisponible.") from exc
    if not response.ok:
        raise MultiplatformAPIError(f"API multiplateforme : réponse HTTP {response.status_code}.")
    if raw:
        return bytes(response.content)
    try:
        return response.json()
    except ValueError as exc:
        raise MultiplatformAPIError("Réponse API multiplateforme invalide.") from exc


def verify_identity(supabase_client, expected_user_id: str) -> bool:
    data = _request(supabase_client, "GET", "/v1/me")
    actual = str((data.get("user") or {}).get("id") or "")
    if not actual or actual != str(expected_user_id):
        raise MultiplatformAPIError("L'identité retournée par l'API ne correspond pas au compte connecté.")
    return True


def list_conversations(supabase_client, workspace="personal", limit=50):
    data = _request(supabase_client, "GET", "/v1/conversations",
                    params={"workspace": workspace, "limit": min(max(int(limit), 1), 100)})
    return data.get("conversations", [])


def get_history(supabase_client, session_id, workspace="personal", limit=30):
    path = "/v1/conversations/" + quote(str(session_id), safe="") + "/messages"
    data = _request(supabase_client, "GET", path,
                    params={"workspace": workspace, "limit": min(max(int(limit), 1), 100)})
    return data.get("messages", [])


def list_memories(supabase_client, workspace="personal"):
    data = _request(supabase_client, "GET", "/v1/memories", params={"workspace": workspace})
    return data.get("memories", [])


def add_memory(supabase_client, content, workspace="personal", project_id=None):
    data = _request(supabase_client, "POST", "/v1/memories",
                    params={"workspace": workspace},
                    payload={"content": content, "project_id": project_id})
    memory = data.get("memory")
    return [memory] if isinstance(memory, dict) else []


def delete_memory(supabase_client, memory_id, workspace="personal"):
    return _request(supabase_client, "DELETE", "/v1/memories/" + quote(str(memory_id), safe=""),
                    params={"workspace": workspace})


def list_projects(supabase_client, limit=50):
    data = _request(supabase_client, "GET", "/v1/projects",
                    params={"limit": min(max(int(limit), 1), 100)})
    return data.get("projects", [])


def list_documents(supabase_client, workspace="personal"):
    data = _request(supabase_client, "GET", "/v1/documents", params={"workspace": workspace})
    return data.get("documents", [])


def download_document(supabase_client, path, workspace="personal"):
    return _request(supabase_client, "GET", "/v1/documents/download",
                    params={"workspace": workspace, "path": path}, raw=True)


def upload_document(supabase_client, filename, content, workspace="personal"):
    files = {"file": (str(filename or "document.pdf"), BytesIO(bytes(content)), "application/pdf")}
    return _request(supabase_client, "POST", "/v1/documents",
                    params={"workspace": workspace}, files=files)
