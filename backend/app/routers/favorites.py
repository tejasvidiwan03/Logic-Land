from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.favorite import FavoriteOut
from app.services import game_service

router = APIRouter(prefix="/api/favorites", tags=["favorites"])


@router.get("", response_model=list[FavoriteOut])
async def get_favorites(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = await game_service.list_favorites(db, current_user.id)
    return [
        FavoriteOut(id=fav.id, game_id=game.id, title=game.title, kind=game.kind, created_at=fav.created_at)
        for fav, game in rows
    ]


@router.post("/{game_id}", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED)
async def add_favorite(game_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    fav = await game_service.add_favorite(db, current_user.id, game_id)
    game = await game_service.get_game(db, current_user.id, game_id)
    return FavoriteOut(id=fav.id, game_id=game.id, title=game.title, kind=game.kind, created_at=fav.created_at)


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favorite(game_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await game_service.remove_favorite(db, current_user.id, game_id)
