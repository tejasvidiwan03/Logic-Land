from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.history import HistoryItemOut, HistoryListResponse
from app.services import game_service

router = APIRouter(prefix="/api", tags=["history"])


@router.get("/history", response_model=HistoryListResponse)
async def get_history(
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows, total = await game_service.list_history(db, current_user.id, limit, offset)
    items = [
        HistoryItemOut(id=h.id, game_id=g.id, title=g.title, kind=g.kind, action=h.action, created_at=h.created_at)
        for h, g in rows
    ]
    return HistoryListResponse(total=total, limit=limit, offset=offset, items=items)
