"""Authenticated PDF endpoints for the SOW IA multiplatform API."""
from urllib.parse import quote

import api.main as api
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route


async def documents(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from document_storage import display_document_name, list_documents
        rows = list_documents(client, user, workspace_id=workspace)
    except RuntimeError:
        return api._error("service_not_configured", "Service de documents indisponible.", 503)
    except Exception:
        return api._error("documents_unavailable", "Documents temporairement indisponibles.", 503)
    safe_rows = []
    for row in rows:
        if isinstance(row, dict) and row.get("path") and row.get("name"):
            safe_rows.append({
                "name": str(row["name"]),
                "display_name": display_document_name(row["name"]),
                "path": str(row["path"]),
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
            })
    return JSONResponse({"workspace": workspace, "documents": safe_rows})


async def upload_document(request: Request) -> JSONResponse:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    try:
        from document_storage import MAX_DOCUMENT_BYTES
        raw_length = request.headers.get("content-length")
        if not raw_length:
            return api._error("content_length_required", "Taille du fichier requise.", 411)
        try:
            request_length = int(raw_length)
        except ValueError:
            return api._error("invalid_content_length", "Taille de requête invalide.", 400)
        if request_length > MAX_DOCUMENT_BYTES + 1024 * 1024:
            return api._error("file_too_large", "Le fichier dépasse la limite de 10 Mo.", 413)
        async with request.form(max_files=1, max_fields=2, max_part_size=MAX_DOCUMENT_BYTES) as form:
            uploaded = form.get("file")
            if uploaded is None or not hasattr(uploaded, "read"):
                return api._error("missing_file", "Fichier PDF manquant.", 400)
            filename = uploaded.filename or "document.pdf"
            payload = await uploaded.read(MAX_DOCUMENT_BYTES + 1)
        if len(payload) > MAX_DOCUMENT_BYTES:
            return api._error("file_too_large", "Le fichier dépasse la limite de 10 Mo.", 413)
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from document_storage import upload_document as store_document
        path = store_document(client, user, filename, payload, workspace_id=workspace)
    except ValueError as exc:
        return api._error("invalid_document", str(exc), 400)
    except RuntimeError:
        return api._error("service_not_configured", "Service de documents indisponible.", 503)
    except Exception:
        return api._error("upload_failed", "Import PDF impossible pour le moment.", 503)
    return JSONResponse({"workspace": workspace, "path": path}, status_code=201)


async def download_document(request: Request) -> Response:
    token = api._bearer_token(request)
    if not token:
        return api._error("unauthorized", "Connexion requise.", 401)
    workspace = api._workspace(request)
    if workspace is None:
        return api._error("invalid_workspace", "Espace de travail invalide.", 400)
    path = request.query_params.get("path", "")
    if not path:
        return api._error("missing_path", "Chemin du document manquant.", 400)
    try:
        user = api._resolve_user(token)
        client = api._create_user_client(token)
        from document_storage import display_document_name, download_document as read_document
        payload = read_document(client, user, path, workspace_id=workspace)
        filename = display_document_name(path.rsplit("/", 1)[-1])
    except (PermissionError, ValueError):
        return api._error("document_not_found", "Document introuvable.", 404)
    except RuntimeError:
        return api._error("service_not_configured", "Service de documents indisponible.", 503)
    except Exception:
        return api._error("download_failed", "Téléchargement impossible pour le moment.", 503)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(content=payload, media_type="application/pdf", headers=headers)


routes = [
    Route("/v1/documents", documents, methods=["GET"]),
    Route("/v1/documents", upload_document, methods=["POST"]),
    Route("/v1/documents/download", download_document, methods=["GET"]),
]
