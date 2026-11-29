"""Direct browser-to-Supabase private PDF upload for SOW IA."""
from types import SimpleNamespace
import os
import time
import uuid
from urllib.parse import urljoin, urlsplit

import streamlit as st

from document_storage import (
    BUCKET_NAME,
    MAX_DOCUMENT_BYTES,
    _validate_pdf,
    _workspace,
    _user_prefix,
    download_document,
)
from sowia_supabase_auth import _supabase_project_url, _supabase_public_key

MAX_PDF_BYTES = MAX_DOCUMENT_BYTES
_SIGNED_UPLOAD_TTL_SECONDS = 7000

_COMPONENT_HTML = """
<div class="sowia-upload">
  <label for="sowia-pdf-file">Choisir un fichier PDF</label>
  <input id="sowia-pdf-file" type="file" accept=".pdf,application/pdf">
  <div id="sowia-pdf-selected" class="sowia-selected">Aucun document sélectionné</div>
  <button id="sowia-pdf-submit" type="button" disabled>Transférer vers le Laboratoire PDF</button>
  <div id="sowia-pdf-status" role="status" aria-live="polite"></div>
  <div class="sowia-hint">PDF uniquement · 10 Mo maximum · transfert privé et sécurisé</div>
</div>
"""

_COMPONENT_CSS = """
.sowia-upload { display:flex; flex-direction:column; gap:.65rem; color:var(--st-text-color); font-family:var(--st-font); }
.sowia-upload label { font-weight:700; font-size:.96rem; }
.sowia-upload input { width:100%; min-width:0; padding:.7rem; border:1px solid var(--st-border-color); border-radius:10px; background:var(--st-secondary-background-color); color:var(--st-text-color); }
.sowia-selected { overflow-wrap:anywhere; font-size:.88rem; color:var(--st-text-color); }
.sowia-upload button { width:100%; min-height:2.9rem; border:1px solid var(--st-primary-color); border-radius:11px; background:var(--st-primary-color); color:white; font-weight:750; cursor:pointer; padding:.65rem 1rem; }
.sowia-upload button:disabled { opacity:.55; cursor:not-allowed; }
#sowia-pdf-status { min-height:1.25rem; font-size:.88rem; overflow-wrap:anywhere; }
.sowia-hint { color:var(--st-secondary-text-color); font-size:.78rem; }
"""

_COMPONENT_JS = """
export default function(component) {
  const { parentElement, data, setStateValue } = component;
  const input = parentElement.querySelector("#sowia-pdf-file");
  const button = parentElement.querySelector("#sowia-pdf-submit");
  const selectedLabel = parentElement.querySelector("#sowia-pdf-selected");
  const status = parentElement.querySelector("#sowia-pdf-status");

  input.onchange = () => {
    const file = input.files && input.files[0];
    button.disabled = !file;
    selectedLabel.textContent = file
      ? file.name + " · " + (file.size / 1048576).toFixed(2) + " Mo"
      : "Aucun document sélectionné";
    status.textContent = "";
  };

  button.onclick = async () => {
    const file = input.files && input.files[0];
    if (!file) {
      status.textContent = "Sélectionnez d'abord un fichier PDF.";
      return;
    }
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      status.textContent = "Seuls les fichiers PDF sont acceptés.";
      return;
    }
    if (!file.size || file.size > data.max_bytes) {
      status.textContent = "Le PDF doit peser au maximum 10 Mo.";
      return;
    }

    try {
      const header = new Uint8Array(await file.slice(0, 1024).arrayBuffer());
      const signature = [37, 80, 68, 70, 45];
      let validHeader = false;
      for (let i = 0; i <= header.length - signature.length; i++) {
        if (signature.every((value, offset) => header[i + offset] === value)) {
          validHeader = true;
          break;
        }
      }
      if (!validHeader) {
        status.textContent = "Le fichier sélectionné ne semble pas être un PDF valide.";
        return;
      }

      button.disabled = true;
      status.textContent = "Transfert sécurisé en cours…";
      const response = await fetch(data.signed_url, {
        method: "PUT",
        headers: {
          "apikey": data.public_key,
          "Content-Type": "application/pdf",
          "cache-control": "max-age=3600",
          "x-upsert": "false"
        },
        body: file
      });

      if (!response.ok) {
        let detail = "";
        try { detail = await response.text(); } catch (_) {}
        setStateValue("failed", {
          error: (detail || ("HTTP " + response.status)).slice(0, 180),
          request_id: data.request_id
        });
        status.textContent = "Le transfert a été refusé. Vous pouvez réessayer.";
        button.disabled = false;
        return;
      }

      status.textContent = "PDF transmis. Vérification de sécurité…";
      setStateValue("uploaded", {
        path: data.path,
        name: file.name,
        size: file.size,
        request_id: data.request_id
      });
    } catch (error) {
      setStateValue("failed", {
        error: String(error && error.message ? error.message : "Connexion au stockage interrompue").slice(0, 180),
        request_id: data.request_id
      });
      status.textContent = "Connexion interrompue pendant le transfert. Réessayez.";
      button.disabled = false;
    }
  };

  return () => {
    input.onchange = null;
    button.onclick = null;
  };
}
"""

_pdf_upload_component = st.components.v2.component(
    "sowia_direct_browser_pdf_upload",
    html=_COMPONENT_HTML,
    css=_COMPONENT_CSS,
    js=_COMPONENT_JS,
)


def _response_value(response, *names):
    if isinstance(response, dict):
        for name in names:
            value = response.get(name)
            if value:
                return value
    for name in names:
        value = getattr(response, name, None)
        if value:
            return value
    return None


def _signed_upload_details(client, user, workspace_id="personal"):
    """Create a unique, short-lived signed upload capability for this user."""
    prefix = _user_prefix(user)
    workspace = _workspace(workspace_id)
    path = f"{prefix}/{workspace}/analyse_{uuid.uuid4().hex}.pdf"
    response = client.storage.from_(BUCKET_NAME).create_signed_upload_url(path)
    token = _response_value(response, "token")
    signed_url = _response_value(response, "signed_url", "signedUrl")
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Jeton temporaire Supabase invalide.")
    if not isinstance(signed_url, str) or not signed_url.strip():
        raise RuntimeError("URL temporaire de transfert Supabase absente.")

    project_url = _supabase_project_url()
    if signed_url.startswith("/"):
        signed_url = urljoin(project_url + "/", signed_url.lstrip("/"))
    parsed = urlsplit(signed_url)
    expected = urlsplit(project_url)
    if (
        parsed.scheme != "https"
        or parsed.netloc != expected.netloc
        or "/storage/v1/object/upload/sign/" not in parsed.path
        or not parsed.query
    ):
        raise RuntimeError("URL temporaire de transfert Supabase non conforme.")
    return path, token, signed_url


def create_signed_pdf_upload(client, user, workspace_id="personal"):
    """Compatibility helper: return the private path and short-lived token."""
    path, token, _signed_url = _signed_upload_details(client, user, workspace_id)
    return path, token


def _result_value(result, name):
    if isinstance(result, dict):
        return result.get(name)
    return getattr(result, name, None)


def _clear_upload_state(state_key):
    st.session_state.pop(state_key, None)


def render_direct_pdf_upload(
    client, user, workspace_id="personal", *, key="sowia_pdf_upload"
):
    """Upload the browser File directly to Supabase, then verify it server-side."""
    workspace = _workspace(workspace_id)
    _user_prefix(user)

    upload_state_key = key + "_signed_upload"
    state = st.session_state.get(upload_state_key)
    now = time.time()
    if (
        not isinstance(state, dict)
        or not state.get("path")
        or not state.get("signed_url")
        or float(state.get("expires_at", 0) or 0) <= now
    ):
        try:
            path, token, signed_url = _signed_upload_details(client, user, workspace)
            state = {
                "path": path,
                "token": token,
                "signed_url": signed_url,
                "expires_at": now + _SIGNED_UPLOAD_TTL_SECONDS,
                "request_id": uuid.uuid4().hex,
            }
            st.session_state[upload_state_key] = state
        except Exception as exc:
            detail = str(getattr(exc, "message", "") or str(exc)).strip()
            error = "Préparation du transfert Supabase impossible : " + (" ".join(detail.split())[:180] or type(exc).__name__)
            st.error(error)
            return SimpleNamespace(uploaded=False, file_name=None, file_size=None, file_path=None, content=None, upload_error=error)

    try:
        component_result = _pdf_upload_component(
            data={
                "signed_url": state["signed_url"],
                "public_key": _supabase_public_key(),
                "path": state["path"],
                "request_id": state["request_id"],
                "max_bytes": MAX_PDF_BYTES,
            },
            default={"uploaded": None, "failed": None},
            on_uploaded_change=lambda: None,
            on_failed_change=lambda: None,
            key=f"{key}_{state['request_id']}",
        )
    except Exception as exc:
        detail = str(getattr(exc, "message", "") or str(exc)).strip()
        error = "Le module de transfert PDF n'a pas pu démarrer : " + (" ".join(detail.split())[:180] or type(exc).__name__)
        st.error(error)
        return SimpleNamespace(uploaded=False, file_name=None, file_size=None, file_path=None, content=None, upload_error=error)

    failed = _result_value(component_result, "failed")
    if failed:
        request_id = _result_value(failed, "request_id")
        if request_id == state["request_id"]:
            detail = str(_result_value(failed, "error") or "Erreur de connexion au stockage.")
            _clear_upload_state(upload_state_key)
            error = "Transfert Supabase refusé : " + " ".join(detail.split())[:180]
            st.error(error)
            return SimpleNamespace(uploaded=False, file_name=None, file_size=None, file_path=None, content=None, upload_error=error)

    uploaded = _result_value(component_result, "uploaded")
    if not uploaded:
        return SimpleNamespace(uploaded=False, file_name=None, file_size=None, file_path=None, content=None, upload_error=None)

    request_id = _result_value(uploaded, "request_id")
    uploaded_path = _result_value(uploaded, "path")
    filename = str(_result_value(uploaded, "name") or "document.pdf")
    if request_id != state["request_id"] or uploaded_path != state["path"]:
        _clear_upload_state(upload_state_key)
        error = "La confirmation du transfert ne correspond pas au fichier attendu."
        st.error(error)
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=None, file_path=None, content=None, upload_error=error)

    if not os.path.basename(filename).lower().endswith(".pdf"):
        _clear_upload_state(upload_state_key)
        error = "Seuls les fichiers PDF sont acceptés."
        st.error(error)
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=None, file_path=None, content=None, upload_error=error)

    try:
        payload = bytes(download_document(client, user, uploaded_path, workspace))
        if not payload or len(payload) > MAX_PDF_BYTES:
            raise ValueError("Le PDF doit peser au maximum 10 Mo et contenir des données.")
        _validate_pdf(payload)
    except Exception as exc:
        try:
            client.storage.from_(BUCKET_NAME).remove([uploaded_path])
        except Exception:
            pass
        _clear_upload_state(upload_state_key)
        detail = str(getattr(exc, "message", "") or str(exc)).strip()
        error = "Le PDF transmis n'a pas passé la vérification : " + (" ".join(detail.split())[:180] or type(exc).__name__)
        st.error(error)
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=None, file_path=None, content=None, upload_error=error)

    _clear_upload_state(upload_state_key)
    st.success("PDF transmis directement et vérifié dans votre espace privé.")
    return SimpleNamespace(
        uploaded=True,
        file_name=os.path.basename(filename),
        file_size=len(payload),
        file_path=uploaded_path,
        content=payload,
        upload_error=None,
    )
