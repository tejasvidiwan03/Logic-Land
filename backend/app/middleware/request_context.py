"""
Request ID / Correlation ID middleware.

- Generates a request_id for every inbound request (or reuses an
  incoming X-Request-ID, e.g. forwarded by an ALB/CloudFront edge).
- Accepts/propagates an X-Correlation-ID so multiple requests that are
  part of one logical user action (e.g. frontend retries) can be tied
  together across log lines and services.
- Publishes both via contextvars so log records can include them
  automatically (see app/logging_config.py's RequestContextFilter),
  without threading them through every function signature.
- Echoes both back as response headers for client-side / edge-log
  correlation.
"""
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")
correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")

REQUEST_ID_HEADER = "X-Request-ID"
CORRELATION_ID_HEADER = "X-Correlation-ID"


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        correlation_id = request.headers.get(CORRELATION_ID_HEADER) or request_id

        req_token = request_id_ctx.set(request_id)
        corr_token = correlation_id_ctx.set(correlation_id)
        request.state.request_id = request_id
        request.state.correlation_id = correlation_id

        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(req_token)
            correlation_id_ctx.reset(corr_token)

        response.headers[REQUEST_ID_HEADER] = request_id
        response.headers[CORRELATION_ID_HEADER] = correlation_id
        return response
