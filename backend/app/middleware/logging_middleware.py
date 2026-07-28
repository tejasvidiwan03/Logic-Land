"""HTTP access-logging middleware: method, path, status, duration, client."""
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.logging_config import get_logger

logger = get_logger("http")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.monotonic()
        client_host = request.client.host if request.client else "-"

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = int((time.monotonic() - start) * 1000)
            logger.exception(
                "%s %s -> UNHANDLED ERROR (%sms) client=%s",
                request.method, request.url.path, duration_ms, client_host,
            )
            raise

        duration_ms = int((time.monotonic() - start) * 1000)
        logger.info(
            "%s %s -> %s (%sms) client=%s",
            request.method, request.url.path, response.status_code, duration_ms, client_host,
        )
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        return response
