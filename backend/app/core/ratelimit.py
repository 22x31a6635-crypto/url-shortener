"""Rate limiting (slowapi). In-memory storage: use Redis if you run many workers."""
from fastapi import Request
from slowapi import Limiter

from app.core.config import settings
from app.services.clientinfo import client_ip


def _key(request: Request) -> str:
    return client_ip(request)


limiter = Limiter(
    key_func=_key,
    default_limits=[settings.default_rate_limit],
    enabled=settings.rate_limit_enabled,
)
