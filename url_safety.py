"""Validation helpers for links returned by external search providers."""
import ipaddress
from urllib.parse import urlsplit, urlunsplit


_BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".lan")
_BLOCKED_HOSTS = {"localhost", "localhost.localdomain"}


def normalize_public_http_url(value):
    """Return a normalized HTTP(S) URL and hostname, or None for unsafe input."""
    url = str(value or "").strip()
    if not url or any(char.isspace() or ord(char) < 32 for char in url):
        return None

    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        # Accessing .port also validates malformed/out-of-range port values.
        parsed.port
    except ValueError:
        return None

    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    if not hostname or parsed.username is not None or parsed.password is not None:
        return None

    hostname = hostname.rstrip(".").lower()
    if not hostname or hostname in _BLOCKED_HOSTS:
        return None
    if any(hostname.endswith(suffix) for suffix in _BLOCKED_HOST_SUFFIXES):
        return None

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        # Single-label hostnames are generally local network names, not public sources.
        if "." not in hostname:
            return None
        try:
            hostname.encode("idna")
        except UnicodeError:
            return None
    else:
        if not address.is_global:
            return None

    normalized = urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc,
        parsed.path,
        parsed.query,
        "",
    ))
    return normalized, hostname
