"""Reliable browser-native PDF upload through Streamlit and Supabase Storage."""
from types import SimpleNamespace
import hashlib
import uuid

import streamlit as st

from document_storage import BUCKET_NAME, _workspace, _user_prefix

MAX_PDF_BYTES = 10 * 1024 * 1024


def _capture_uploaded_pdf(widget_key, captured_key):
    """Persist the selected browser file before Streamlit reruns the page."""
    selected = st.session_state.get(widget_key)
    if selected is None:
        return
    try:
        payload = selected.getvalue()
    except Exception:
        return
    st.session_state[captured_key] = {
        "name": str(getattr(selected, "name", "") or "document.pdf"),
        "payload": payload,
    }


def create_signed_pdf_upload(client, user, workspace_id="personal"):
    """Create a private, one-time upload token for the authenticated user."""
    prefix = _user_prefix(user)
    workspace = _workspace(workspace_id)
    path = f"{prefix}/{workspace}/analyse_{__import__('uuid').uuid4().hex}.pdf"
    response = client.storage.from_(BUCKET_NAME).create_signed_upload_url(path)
    token = response.get("token") if isinstance(response, dict) else getattr(response, "token", None)
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Jeton temporaire Supabase invalide.")
    return path, token


def render_direct_pdf_upload(
    client, user, workspace_id="personal", *, key="sowia_pdf_upload"
):
    """Capture a browser selection and upload it only after an explicit click."""
    # A browser can keep displaying a selected filename after its Streamlit
    # websocket session has reconnected, even though the server-side upload
    # object has been discarded. Rotate the widget key on that condition so
    # the stale browser selection is cleared and can be uploaded again.
    widget_nonce_key = key + "_widget_nonce"
    widget_nonce = st.session_state.get(widget_nonce_key, "initial")
    widget_key = key + "_file_" + str(widget_nonce)
    captured_key = key + "_captured_file"

    # Let Streamlit complete its normal browser-to-server transfer. The 10 MB
    # product limit is checked below, after receipt, so the browser does not
    # silently suppress the submit action for an oversized selection.
    selected = st.file_uploader(
        "Choisir le PDF à transférer",
        type=["pdf"],
        accept_multiple_files=False,
        key=widget_key,
        help="PDF uniquement · 10 Mo maximum.",
        on_change=_capture_uploaded_pdf,
        args=(widget_key, captured_key),
    )

    captured = st.session_state.get(captured_key)
    if selected is not None:
        try:
            payload = selected.getvalue()
            if isinstance(payload, bytes):
                captured = {
                    "name": str(getattr(selected, "name", "") or "document.pdf"),
                    "payload": payload,
                }
                st.session_state[captured_key] = captured
        except Exception:
            pass

    # Always render the action. Clicking it causes a fresh server rerun and
    # re-reads the widget state, which avoids hiding the only recovery action
    # when the browser has displayed a filename but the first rerun had no
    # UploadedFile object yet.
    submitted = st.button(
        "Transférer vers le Laboratoire PDF",
        key=key + "_submit",
        type="primary",
        use_container_width=True,
    )

    if submitted:
        selected_now = st.session_state.get(widget_key)
        if selected_now is not None:
            try:
                payload_now = selected_now.getvalue()
                if isinstance(payload_now, bytes):
                    captured = {
                        "name": str(getattr(selected_now, "name", "") or "document.pdf"),
                        "payload": payload_now,
                    }
                    st.session_state[captured_key] = captured
            except Exception:
                pass

    has_file = isinstance(captured, dict) and isinstance(captured.get("payload"), bytes)
    if not has_file:
        notice_key = key + "_upload_notice"
        notice = st.session_state.pop(notice_key, None)
        if notice:
            st.warning(notice)
        if submitted:
            # Do not leave a stale filename selected in the browser. Streamlit
            # can retain the frontend label after a websocket reconnect while
            # the server-side UploadedFile has already been evicted.
            st.session_state.pop(captured_key, None)
            st.session_state[notice_key] = (
                "La connexion de transfert a été interrompue avant la réception du PDF. "
                "La sélection précédente a été réinitialisée : choisissez à nouveau le fichier, "
                "attendez la fin du chargement, puis relancez le transfert."
            )
            st.session_state[widget_nonce_key] = uuid.uuid4().hex
            st.rerun()
        else:
            st.caption("Choisissez un PDF, attendez la fin du chargement, puis appuyez sur le bouton de transfert.")
        return SimpleNamespace(uploaded=False, file_name=None, file_size=None, file_path=None, upload_error=None)

    filename = str(captured.get("name") or "document.pdf")
    payload = captured["payload"]
    st.caption(f"PDF détecté : {filename} · {len(payload) / 1048576:.2f} Mo")

    if not submitted:
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=len(payload), file_path=None, upload_error=None)

    if not filename.lower().endswith(".pdf"):
        error = "Format non PDF."
        st.error("Seuls les fichiers PDF sont acceptés.")
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=len(payload), file_path=None, upload_error=error)
    if not payload or len(payload) > MAX_PDF_BYTES:
        error = "Taille PDF invalide."
        st.error("Le PDF doit contenir des données et peser au maximum 10 Mo.")
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=len(payload), file_path=None, upload_error=error)
    if b"%PDF-" not in payload[:1024]:
        error = "Signature PDF invalide."
        st.error("Le fichier sélectionné ne semble pas être un PDF valide.")
        return SimpleNamespace(uploaded=False, file_name=filename, file_size=len(payload), file_path=None, upload_error=error)

    fingerprint = hashlib.sha256(filename.encode("utf-8") + bytes([0]) + payload).hexdigest()
    fingerprint_key = key + "_uploaded_fingerprint"
    if st.session_state.get(fingerprint_key) == fingerprint:
        return SimpleNamespace(
            uploaded=True, file_name=filename, file_size=len(payload),
            file_path=st.session_state.get(key + "_uploaded_path"), upload_error=None,
        )

    try:
        path, token = create_signed_pdf_upload(client, user, workspace_id)
        with st.spinner("Transfert sécurisé du PDF vers Supabase…"):
            client.storage.from_(BUCKET_NAME).upload_to_signed_url(
                path, token, payload,
                file_options={"content-type": "application/pdf", "cache-control": "3600"},
            )
        st.session_state[fingerprint_key] = fingerprint
        st.session_state[key + "_uploaded_path"] = path
        st.session_state.pop(captured_key, None)
        st.success("PDF transmis. Vérification et lecture par SOW IA…")
        return SimpleNamespace(
            uploaded=True, file_name=filename, file_size=len(payload),
            file_path=path, upload_error=None,
        )
    except Exception as exc:
        detail = str(getattr(exc, "message", "") or str(exc)).strip()
        detail = " ".join(detail.split())[:180]
        error = "Transfert Supabase refusé : " + (detail or type(exc).__name__)
        st.error(error)
        return SimpleNamespace(
            uploaded=False, file_name=filename, file_size=len(payload),
            file_path=None, upload_error=error,
        )
