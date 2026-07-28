"""
Health, readiness, and liveness endpoints.

These map directly onto AWS/ECS/EB/App Runner and load-balancer health
check conventions:

  - /api/health/live   -> "is the process up at all?" (liveness probe;
                           orchestrators restart the container if this fails)
  - /api/health/ready  -> "can this instance actually serve traffic?"
                           (readiness probe; checks the DB connection.
                           Load balancers stop routing to an instance
                           that fails this, without restarting it)
  - /api/health        -> general status payload for humans/uptime checks

None of these ever touch GEMINI_API_KEY or any other secret.
"""
import time

from fastapi import APIRouter, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.config import settings
from app.database import get_db

router = APIRouter(prefix="/api/health", tags=["health"])

_started_at = time.monotonic()


@router.get("/live")
async def liveness():
    """Process-level check only — no I/O. Should basically never fail
    unless the event loop itself is wedged."""
    return {"status": "alive", "uptime_seconds": round(time.monotonic() - _started_at, 1)}


@router.get("/ready")
async def readiness(response: Response, db: AsyncSession = Depends(get_db)):
    """Confirms the database is actually reachable before a load balancer
    sends real traffic to this instance."""
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False

    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {"status": "ready" if db_ok else "not_ready", "database": "up" if db_ok else "down"}


@router.get("")
async def health():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "uptime_seconds": round(time.monotonic() - _started_at, 1),
    }
