"""Authenticated SOW IA memory and project synchronization endpoints."""
import api.main as api
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route


async def memories(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from cloud_storage import list_memories
        rows = list_memories(client, user, workspace_id=workspace) or []
    except RuntimeError:
        return api._error("service_not_configured", "Service mémoire indisponible.", 503)
    except Exception:
        return api._error("memory_unavailable", "Mémoire temporairement indisponible.", 503)
    safe_rows = [
        {"id": row.get("id"), "content": row.get("content"),
         "created_at": row.get("created_at"), "project_id": row.get("project_id")}
        for row in rows if isinstance(row, dict) and isinstance(row.get("content"), str)
    ]
    return JSONResponse({"workspace": workspace, "memories": safe_rows})


async def create_memory(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    try:
        payload = await request.json()
    except Exception:
        return api._error("invalid_json", "Corps JSON invalide.", 400)
    if not isinstance(payload, dict):
        return api._error("invalid_memory", "Note mémoire invalide.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from cloud_storage import add_memory
        rows = add_memory(
            client, user, payload.get("content", ""),
            workspace_id=workspace, project_id=payload.get("project_id"),
        ) or []
    except ValueError as exc:
        return api._error("invalid_memory", str(exc), 400)
    except RuntimeError:
        return api._error("service_not_configured", "Service mémoire indisponible.", 503)
    except Exception:
        return api._error("memory_save_failed", "Enregistrement mémoire impossible.", 503)
    if not rows:
        return api._error("memory_save_unconfirmed", "Enregistrement non confirmé.", 503)
    row = rows[0] if isinstance(rows, list) and isinstance(rows[0], dict) else {}
    return JSONResponse({
        "workspace": workspace,
        "memory": {"id": row.get("id"), "content": row.get("content"),
                   "created_at": row.get("created_at"), "project_id": row.get("project_id")},
    }, status_code=201)


async def delete_memory(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    memory_id = request.path_params.get("memory_id", "")
    if not memory_id or len(memory_id) > 128:
        return api._error("invalid_memory_id", "Identifiant mémoire invalide.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from cloud_storage import delete_memory
        deletion = delete_memory(client, user, memory_id, workspace_id=workspace)
        if not getattr(deletion, "data", None):
            return api._error("memory_not_found", "Note mémoire introuvable.", 404)
    except RuntimeError:
        return api._error("service_not_configured", "Service mémoire indisponible.", 503)
    except Exception:
        return api._error("memory_delete_failed", "Suppression mémoire impossible.", 503)
    return JSONResponse({"deleted": True, "workspace": workspace})


async def projects(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    limit = api._bounded_limit(request, 50, 100)
    if limit is None:
        return api._error("invalid_limit", "Limite invalide.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from cloud_storage import list_global_projects
        rows = list_global_projects(client, user, limit=limit) or []
    except RuntimeError:
        return api._error("service_not_configured", "Service projets indisponible.", 503)
    except Exception:
        return api._error("projects_unavailable", "Projets temporairement indisponibles.", 503)
    safe_rows = [
        {key: row.get(key) for key in (
            "id", "owner_id", "title", "objective", "country", "target_date",
            "success_metric", "description", "status", "created_at", "updated_at"
        )}
        for row in rows if isinstance(row, dict) and row.get("id") is not None
    ]
    return JSONResponse({"projects": safe_rows})


routes = [
    Route("/v1/memories", memories, methods=["GET"]),
    Route("/v1/memories", create_memory, methods=["POST"]),
    Route("/v1/memories/{memory_id}", delete_memory, methods=["DELETE"]),
    Route("/v1/projects", projects, methods=["GET"]),
]
