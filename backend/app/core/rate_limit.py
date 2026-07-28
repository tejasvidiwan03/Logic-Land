"""
Rate limiting, built on slowapi (a Flask-Limiter-style wrapper around the
`limits` library for ASGI apps).

Limits are keyed by client IP. When TRUST_PROXY_HEADERS is enabled (i.e.
the app sits behind an ALB / CloudFront / nginx that sets
X-Forwarded-For), the *first* address in that header is used instead of
the socket peer address (which would otherwise just be the load
balancer/proxy for every request).
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.requests import Request

from app.config import settings


def _client_ip(request: Request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(
    key_func=_client_ip,
    default_limits=[settings.RATE_LIMIT_DEFAULT] if settings.RATE_LIMIT_ENABLED else [],
    enabled=settings.RATE_LIMIT_ENABLED,
    headers_enabled=True,  # adds X-RateLimit-* response headers
)
