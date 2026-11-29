"""Read-only HTTP reachability checks for SOW IA public services.

Only fixed, public SOW IA endpoints are probed. No credentials, response bodies,
or user data are sent or stored. The probe reads at most one response byte.
"""
from __future__ import annotations

from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SERVICE_ENDPOINTS = (
    ("Application SOW IA (Render)", "https://sowia.onrender.com/"),
    ("Site public SOW IA", "https://sowia-public.onrender.com/"),
)


def _check_endpoint(label: str, url: str, opener, timeout: float) -> dict:
    started = monotonic()
    request = Request(
        url,
        headers={
            "User-Agent": "SOWIA-ReadOnly-HealthCheck/1.0",
            "Range": "bytes=0-0",
        },
        method="GET",
    )
    try:
        response = opener(request, timeout=timeout)
        try:
            status_code = int(response.getcode() or 0)
            response.read(1)
        finally:
            response.close()
    except HTTPError as exc:
        status_code = int(exc.code)
        exc.close()
    except (URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", None)
        error_name = type(reason).__name__ if reason is not None else type(exc).__name__
        return {
            "Composant": label,
            "État": "À vérifier",
            "Détail": f"Connexion impossible · {error_name}",
        }

    elapsed = monotonic() - started
    reachable = 200 <= status_code < 400
    return {
        "Composant": label,
        "État": "Accessible" if reachable else "À vérifier",
        "Détail": f"HTTP {status_code} · {elapsed:.1f} s",
    }


def build_service_checks(opener=urlopen, timeout: float = 5.0) -> list[dict]:
    """Return read-only availability rows for the fixed public endpoints."""
    if timeout <= 0:
        raise ValueError("Le délai de contrôle doit être positif.")
    return [
        _check_endpoint(label, url, opener, timeout)
        for label, url in SERVICE_ENDPOINTS
    ]
