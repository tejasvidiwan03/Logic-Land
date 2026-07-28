from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from app.config import settings
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.database import get_db
from app.models.user import User
from app.schemas.game import GameListItem, GameListResponse, GameOut, GenerateGameRequest
from app.services import game_service
from app.services.generation_orchestrator import generate_game_stream

router = APIRouter(prefix="/api", tags=["games"])


@router.post("/generate-game")
@limiter.limit(settings.RATE_LIMIT_GENERATE)
async def generate_game(
    payload: GenerateGameRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Streams Server-Sent-Event frames while a game is generated:

      data: {"type": "thinking", ...}
      data: {"type": "chunk", "content": "..."}      (repeated, token-by-token)
      data: {"type": "retry", ...}                    (only if validation failed once)
      data: {"type": "done", "game_id": 1, ...}        (success — game is saved)
      data: {"type": "error", "message": "...", ...}   (failure — nothing saved)

    Intended to be consumed with `fetch()` + a ReadableStream reader on the
    client, paired with an AbortController so navigating away or clicking
    "stop" cancels the request (detected server-side via
    `request.is_disconnected()`).
    """
    return StreamingResponse(
        generate_game_stream(prompt=payload.prompt, user=current_user, db=db, request=request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # disable nginx buffering, if ever deployed behind it
        },
    )


@router.get("/games", response_model=GameListResponse)
async def get_games(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    games, favorite_ids, total = await game_service.list_games(db, current_user.id, limit, offset)
    items = [
        GameListItem(id=g.id, title=g.title, kind=g.kind, is_favorite=g.id in favorite_ids, created_at=g.created_at)
        for g in games
    ]
    return GameListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/games/{game_id}", response_model=GameOut)
async def get_game(game_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    game = await game_service.get_game(db, current_user.id, game_id)
    favorite = await game_service.is_favorite(db, current_user.id, game_id)
    return GameOut(
        id=game.id, title=game.title, prompt=game.prompt, kind=game.kind, html_code=game.html_code,
        token_count=game.token_count, response_time_ms=game.response_time_ms,
        is_favorite=favorite, created_at=game.created_at,
    )


@router.delete("/games/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_game(game_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await game_service.delete_game(db, current_user.id, game_id)
