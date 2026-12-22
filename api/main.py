"""SOW IA multiplatform API — secure identity and read-only history boundary.

Only the Supabase publishable/anon key is used. Each protected request validates
its bearer token with Supabase Auth and forwards that same token to PostgREST so
database RLS policies remain authoritative.
"""
from __future__ import annotations

from typing import Any

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from settings import get_setting


def _supabase_credentials() -> tuple[str, str]:
    url = str(get_setting("SUPABASE_URL", "") or "").strip()
    key = str(
        get_setting("SUPABASE_ANON_KEY", "")
        or get_setting("SUPABASE_PUBLISHABLE_KEY", "")
        or ""
    ).strip()
    if not url or not key:
        raise RuntimeError("Supabase authentication is not configured.")
    return url, key


def _create_user_client(access_token: str) -> Any:
    """Create an anon-key client and forward the caller JWT to PostgREST/RLS."""
    from supabase import create_client

    url, key = _supabase_credentials()
    client = create_client(url, key)
    client.postgrest.auth(access_token)
    return client


def _resolve_user(access_token: str) -> Any:
    """Validate the bearer token remotely with Supabase Auth."""
    client = _create_user_client(access_token)
    response = client.auth.get_user(access_token)
    user = getattr(response, "user", response)
    if not user or not getattr(user, "id", None):
        raise PermissionError("Invalid access token.")
    return user


def _bearer_token(request: Request) -> str | None:
    value = request.headers.get("authorization", "")
    scheme, separator, token = value.partition(" ")
    if not separator or scheme.casefold() != "bearer" or not token.strip():
        return None
    return token.strip()


def _error(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def _workspace(request: Request) -> str | None:
    value = request.query_params.get("workspace", "personal")
    return value if value in {"personal", "professional"} else None


def _bounded_limit(request: Request, default: int, maximum: int) -> int | None:
    try:
        value = int(request.query_params.get("limit", str(default)))
    except (TypeError, ValueError):
        return None
    return min(max(value, 1), maximum)


async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "sowia-api", "version": "v1"})


async def me(request: Request) -> JSONResponse:
    token = _bearer_token(request)
    if not token:
        return _error("unauthorized", "Connexion requise.", 401)
    try:
        user = _resolve_user(token)
    except RuntimeError:
        return _error("service_not_configured", "Authentification indisponible.", 503)
    except Exception:
        return _error("unauthorized", "Session invalide ou expirée.", 401)

    return JSONResponse({
        "user": {
            "id": str(user.id),
            "email": str(getattr(user, "email", "") or ""),
        }
    })


async def conversations(request: Request) -> JSONResponse:
    """Return a bounded list of the caller's conversations in one workspace."""
    token = _bearer_token(request)
    if not token:
        return _error("unauthorized", "Connexion requise.", 401)
    workspace = _workspace(request)
    if workspace is None:
        return _error("invalid_workspace", "Espace de travail invalide.", 400)
    limit = _bounded_limit(request, 50, 100)
    if limit is None:
        return _error("invalid_limit", "Limite invalide.", 400)

    try:
        user = _resolve_user(token)
        client = _create_user_client(token)
        from cloud_storage import list_conversations

        rows = list_conversations(client, user, workspace_id=workspace, limit=limit)
    except RuntimeError:
        return _error("service_not_configured", "Service de données indisponible.", 503)
    except Exception:
        return _error("data_unavailable", "Historique temporairement indisponible.", 503)

    safe_rows = [
        {
            "session_id": str(row.get("session_id") or ""),
            "title": str(row.get("title") or "Conversation"),
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
        }
        for row in rows
        if isinstance(row, dict) and row.get("session_id")
    ]
    return JSONResponse({"workspace": workspace, "conversations": safe_rows})


async def conversation_messages(request: Request) -> JSONResponse:
    """Return messages only after resolving the owner and workspace server-side."""
    token = _bearer_token(request)
    if not token:
        return _error("unauthorized", "Connexion requise.", 401)
    workspace = _workspace(request)
    if workspace is None:
        return _error("invalid_workspace", "Espace de travail invalide.", 400)
    limit = _bounded_limit(request, 30, 100)
    if limit is None:
        return _error("invalid_limit", "Limite invalide.", 400)

    session_id = request.path_params.get("session_id", "")
    try:
        from cloud_storage import _session_id, get_history

        session_id = _session_id(session_id)
    except ValueError:
        return _error("invalid_conversation", "Identifiant de conversation invalide.", 400)

    try:
        user = _resolve_user(token)
        client = _create_user_client(token)
        rows = get_history(
            client, user, session_id, limit=limit, workspace_id=workspace
        )
    except RuntimeError:
        return _error("service_not_configured", "Service de données indisponible.", 503)
    except Exception:
        # A foreign or missing conversation must not reveal whether it exists.
        return _error("history_unavailable", "Historique indisponible.", 404)

    safe_messages = [
        {"role": row["role"], "content": row["content"]}
        for row in rows
        if isinstance(row, dict)
        and row.get("role") in {"user", "assistant"}
        and isinstance(row.get("content"), str)
    ]
    return JSONResponse({
        "session_id": session_id,
        "workspace": workspace,
        "messages": safe_messages,
    })


routes = [
    Route("/health", health, methods=["GET"]),
    Route("/v1/me", me, methods=["GET"]),
    Route("/v1/conversations", conversations, methods=["GET"]),
    Route("/v1/conversations/{session_id}/messages", conversation_messages, methods=["GET"]),
]

app = Starlette(debug=False, routes=routes)
allowed_origins = [
    origin.strip()
    for origin in str(get_setting("SOWIA_ALLOWED_ORIGINS", "") or "").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)
