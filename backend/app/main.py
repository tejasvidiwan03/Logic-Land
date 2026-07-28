"""
LogicLand API entrypoint.

    User -> React Frontend -> FastAPI Backend -> Prompt Engineering Layer
         -> Google Gemini API -> Streaming Engine -> Validation Engine
         -> SQLite Database -> Frontend

Middleware stack (outermost first, i.e. runs first on the way in / last
on the way out — see the comment above `add_middleware` calls below for
why they're added in this specific reversed order):

  TrustedHost -> RateLimit -> RequestContext(request/correlation IDs)
  -> AccessLogging -> SecurityHeaders -> CORS -> GZip -> routes
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.core.rate_limit import limiter
from app.database import engine, init_db
from app.logging_config import get_logger, setup_logging
from app.middleware.error_handler import register_exception_handlers
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.request_context import RequestContextMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routers import auth, favorites, games, health, history

setup_logging()
logger = get_logger("main")


def _init_error_monitoring() -> None:
    """Optional Sentry (or compatible) error monitoring. Only activates if
    SENTRY_DSN is configured — never required, never crashes startup if
    the SDK isn't installed."""
    if not settings.SENTRY_DSN:
        return
    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT,
            traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
            send_default_pii=False,
        )
        logger.info("Error monitoring initialized (Sentry).")
    except ImportError:
        logger.warning("SENTRY_DSN is set but 'sentry-sdk' isn't installed — skipping.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s (%s)", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    _init_error_monitoring()
    await init_db()
    logger.info("Database ready.")
    yield
    # --- Graceful shutdown ---
    # The ASGI server (uvicorn/gunicorn) stops accepting new connections and
    # waits for in-flight requests to finish (see --timeout-graceful-shutdown
    # / gunicorn's graceful_timeout in gunicorn_conf.py) before this runs.
    logger.info("Shutting down %s — closing database connections…", settings.APP_NAME)
    await engine.dispose()
    logger.info("Shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend for LogicLand — turns plain-English prompts into playable mini-games via Google Gemini.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    # Swagger/ReDoc/OpenAPI schema are disabled in production by default —
    # they reveal route/schema shape to anyone who finds the URL. Re-enable
    # by setting ENVIRONMENT=staging, or front them with auth/WAF if needed.
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# NOTE on ordering: Starlette wraps middleware in the *reverse* order
# add_middleware() is called — the last one added ends up outermost (sees
# the request first, the response last). Adding GZip first and
# TrustedHost last means: TrustedHost runs first on requests (rejects bad
# Host headers immediately), GZip runs last (compresses the final body).
app.add_middleware(GZipMiddleware, minimum_size=512)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Correlation-ID"],
    expose_headers=["X-Request-ID", "X-Correlation-ID", "X-Process-Time-Ms"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts_list)

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(games.router)
app.include_router(history.router)
app.include_router(favorites.router)


@app.get("/", tags=["health"])
async def root():
    return {"message": "LogicLand API is running. See /docs for the interactive API reference."}
