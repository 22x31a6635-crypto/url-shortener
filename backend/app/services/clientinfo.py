"""Read privacy-friendly information about a visitor from the request."""
import hashlib
import logging
import re
from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlparse

from fastapi import Request
from user_agents import parse as parse_ua

from app.core.config import settings

log = logging.getLogger(__name__)

COUNTRY_HEADERS = ("cf-ipcountry", "x-vercel-ip-country", "x-country-code")


def client_ip(request: Request) -> str:
    """Return the visitor IP. X-Forwarded-For is only trusted when TRUST_PROXY=true."""
    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def visitor_hash(ip: str, user_agent: str) -> str:
    """Hash that changes every day, so a person cannot be followed across days."""
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    raw = f"{settings.secret_key}|{day}|{ip}|{user_agent}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


@lru_cache
def _geoip_reader():
    if not settings.geoip_db_path:
        return None
    try:
        import geoip2.database

        return geoip2.database.Reader(settings.geoip_db_path)
    except Exception as exc:  # missing file or library: analytics still work without country
        log.warning("GeoIP disabled: %s", exc)
        return None


def country_for(request: Request, ip: str) -> str:
    """Country code only (never city). Uses CDN headers first, then optional local GeoIP file."""
    if settings.trust_proxy:
        for header in COUNTRY_HEADERS:
            value = request.headers.get(header, "").strip().upper()
            if re.fullmatch(r"[A-Z]{2}", value) and value not in {"XX", "T1"}:
                return value
    reader = _geoip_reader()
    if reader:
        try:
            return reader.country(ip).country.iso_code or ""
        except Exception:
            return ""
    return ""


def parse_user_agent(ua_string: str) -> tuple[str, str, str]:
    """Return (device, browser, os)."""
    ua = parse_ua(ua_string or "")
    if ua.is_bot:
        device = "bot"
    elif ua.is_tablet:
        device = "tablet"
    elif ua.is_mobile:
        device = "mobile"
    elif ua.is_pc:
        device = "desktop"
    else:
        device = "other"
    return device, (ua.browser.family or "Unknown")[:64], (ua.os.family or "Unknown")[:64]


def referrer_host(referer: str | None) -> str:
    """Keep only the host of the Referer header, never the full URL."""
    if not referer:
        return "direct"
    host = urlparse(referer).hostname
    return (host or "direct")[:255]
