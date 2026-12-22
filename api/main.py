"""SOW IA multiplatform API — first secure authentication boundary.

This API deliberately exposes no model-provider key and uses only the Supabase
publishable/anon key. User identity is validated by Supabase Auth on every
protected request. Data endpoints are added only after this boundary is tested.
"""
from __future__ import annotations

import os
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


def _resolve_user(access_token: str) -> Any:
    """Ask Supabase Auth to validate the bearer token; never decode JWT claims locally."""
    from supabase import create_client

    url, key = _supabase_credentials()
    client = create_client(url, key)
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


async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "sowia-api", "version": "v1"})


async def me(request: Request) -> JSONResponse:
    token = _bearer_token(request)
    if not token:
        return JSONResponse({"error": {"code": "unauthorized", "message": "Connexion requise."}}, status_code=401)
    try:
        user = _resolve_user(token)
    except PermissionError:
        return JSONResponse({"error": {"code": "unauthorized", "message": "Session invalide ou expirée."}}, status_code=401)
    except RuntimeError:
        return JSONResponse({"error": {"code": "service_not_configured", "message": "Authentification indisponible."}}, status_code=503)
    except Exception:
        # Auth provider errors are intentionally not reflected to clients.
        return JSONResponse({"error": {"code": "unauthorized", "message": "Session invalide ou expirée."}}, status_code=401)

    return JSONResponse({
        "user": {
            "id": str(user.id),
            "email": str(getattr(user, "email", "") or ""),
        }
    })


routes = [
    Route("/health", health, methods=["GET"]),
    Route("/v1/me", me, methods=["GET"]),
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
