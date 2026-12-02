"""URL validation and malicious-URL checks."""
import ipaddress
import logging
from urllib.parse import urlparse

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)

# Small starter blocklist. Add more with the BLOCKED_DOMAINS env var
# (comma separated) or replace this with a maintained feed (e.g. URLhaus).
BUILTIN_BLOCKED = {
    "malware.testing.google.test",  # Google's official Safe Browsing test host
}

LOCAL_SUFFIXES = (".local", ".internal", ".localhost", ".lan", ".home.arpa")


class UnsafeURLError(ValueError):
    """Raised when a URL is invalid or not allowed."""


def _blocked_domains() -> set[str]:
    extra = {d.strip().lower() for d in settings.blocked_domains.split(",") if d.strip()}
    return BUILTIN_BLOCKED | extra


def _host_matches(host: str, domains: set[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def validate_destination(url: str) -> str:
    """Validate and clean a destination URL. Returns the cleaned URL or raises UnsafeURLError."""
    url = (url or "").strip()
    if not url:
        raise UnsafeURLError("URL is required")
    if len(url) > settings.max_url_length:
        raise UnsafeURLError(f"URL is too long (max {settings.max_url_length} characters)")
    if any(ch in url for ch in ("\r", "\n", "\t", " ", "\x00")):
        raise UnsafeURLError("URL must not contain spaces or control characters")

    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        parsed.port  # raises ValueError if the port is invalid
    except ValueError:
        raise UnsafeURLError("URL is not valid")

    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http:// and https:// URLs are allowed")
    if not host:
        raise UnsafeURLError("URL must contain a host name")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with a username or password are not allowed")

    # Block private / local addresses
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None  # not an IP address, so it is a normal host name
    if ip is not None:
        if not ip.is_global:
            raise UnsafeURLError("Private or local IP addresses are not allowed")
    elif "." not in host or host == "localhost" or host.endswith(LOCAL_SUFFIXES):
        raise UnsafeURLError("Host name is not allowed")

    # Do not shorten our own links (redirect loops / chains)
    own_host = (urlparse(settings.base_url).hostname or "").lower()
    if own_host and (host == own_host):
        raise UnsafeURLError("You cannot shorten a link that points to this service")

    if _host_matches(host, _blocked_domains()):
        raise UnsafeURLError("This domain is blocked for safety reasons")

    return url


def check_safe_browsing(url: str) -> None:
    """Ask Google Safe Browsing if the URL is dangerous. Skipped if no API key is set.
    If the service is down we allow the link (fail open) but log a warning."""
    if not settings.safe_browsing_api_key:
        return
    body = {
        "client": {"clientId": "smart-url-shortener", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        resp = httpx.post(
            "https://safebrowsing.googleapis.com/v4/threatMatches:find",
            params={"key": settings.safe_browsing_api_key},
            json=body,
            timeout=3.0,
        )
        resp.raise_for_status()
        if resp.json().get("matches"):
            raise UnsafeURLError("This URL was flagged as unsafe by Google Safe Browsing")
    except httpx.HTTPError as exc:
        log.warning("Safe Browsing check failed: %s", exc)
