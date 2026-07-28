"""
Business logic for games, favorites and history — the persistence side
of "every generated game must be saved".
"""
import re

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ResourceNotFoundError
from app.logging_config import get_logger
from app.models.favorite import Favorite
from app.models.game import Game
from app.models.game_history import GameHistory
from app.models.prompt_log import PromptLog

logger = get_logger("games")


def derive_title(prompt: str) -> str:
    if not prompt.strip():
        return "Untitled game"
    words = re.sub(r"[^\w\s]", "", prompt.strip()).split()[:6]
    title = " ".join(words)
    return title[:1].upper() + title[1:] if title else "Untitled game"


def derive_kind(prompt: str) -> str:
    return "Platformer" if re.search(r"jump|platform|mario|climb", prompt, re.IGNORECASE) else "Collector"


async def save_game(
    db: AsyncSession, *, user_id: int, prompt: str, html_code: str,
    model_used: str, token_count: int, response_time_ms: int,
) -> Game:
    game = Game(
        user_id=user_id,
        title=derive_title(prompt),
        prompt=prompt,
        kind=derive_kind(prompt),
        html_code=html_code,
        model_used=model_used,
        token_count=token_count,
        response_time_ms=response_time_ms,
    )
    db.add(game)
    await db.flush()  # get game.id without committing yet

    history_entry = GameHistory(user_id=user_id, game_id=game.id, action="generated")
    db.add(history_entry)

    await db.commit()
    await db.refresh(game)
    logger.info("Saved game id=%s user_id=%s kind=%s", game.id, user_id, game.kind)
    return game


async def log_prompt(
    db: AsyncSession, *, user_id: int | None, game_id: int | None, prompt: str,
    generated_code: str | None, status: str, error_message: str | None,
    attempt_count: int, response_time_ms: int, token_count: int,
) -> PromptLog:
    entry = PromptLog(
        user_id=user_id, game_id=game_id, prompt=prompt, generated_code=generated_code,
        status=status, error_message=error_message, attempt_count=attempt_count,
        response_time_ms=response_time_ms, token_count=token_count,
    )
    db.add(entry)
    await db.commit()
    return entry


async def list_games(db: AsyncSession, user_id: int, limit: int, offset: int):
    total_result = await db.execute(select(func.count()).select_from(Game).where(Game.user_id == user_id))
    total = total_result.scalar_one()

    fav_subq = select(Favorite.game_id).where(Favorite.user_id == user_id)
    result = await db.execute(
        select(Game).where(Game.user_id == user_id).order_by(Game.created_at.desc()).limit(limit).offset(offset)
    )
    games = result.scalars().all()
    favorite_ids = set((await db.execute(fav_subq)).scalars().all())
    return games, favorite_ids, total


async def get_game(db: AsyncSession, user_id: int, game_id: int) -> Game:
    result = await db.execute(select(Game).where(Game.id == game_id, Game.user_id == user_id))
    game = result.scalar_one_or_none()
    if game is None:
        raise ResourceNotFoundError("Game not found.")

    db.add(GameHistory(user_id=user_id, game_id=game.id, action="replayed"))
    await db.commit()
    return game


async def delete_game(db: AsyncSession, user_id: int, game_id: int) -> None:
    result = await db.execute(select(Game).where(Game.id == game_id, Game.user_id == user_id))
    game = result.scalar_one_or_none()
    if game is None:
        raise ResourceNotFoundError("Game not found.")
    await db.delete(game)
    await db.commit()
    logger.info("Deleted game id=%s user_id=%s", game_id, user_id)


async def is_favorite(db: AsyncSession, user_id: int, game_id: int) -> bool:
    result = await db.execute(
        select(Favorite.id).where(Favorite.user_id == user_id, Favorite.game_id == game_id)
    )
    return result.scalar_one_or_none() is not None


async def add_favorite(db: AsyncSession, user_id: int, game_id: int) -> Favorite:
    game_result = await db.execute(select(Game).where(Game.id == game_id, Game.user_id == user_id))
    if game_result.scalar_one_or_none() is None:
        raise ResourceNotFoundError("Game not found.")

    existing = await db.execute(
        select(Favorite).where(Favorite.user_id == user_id, Favorite.game_id == game_id)
    )
    favorite = existing.scalar_one_or_none()
    if favorite is None:
        favorite = Favorite(user_id=user_id, game_id=game_id)
        db.add(favorite)
        await db.commit()
        await db.refresh(favorite)
    return favorite


async def remove_favorite(db: AsyncSession, user_id: int, game_id: int) -> None:
    result = await db.execute(
        select(Favorite).where(Favorite.user_id == user_id, Favorite.game_id == game_id)
    )
    favorite = result.scalar_one_or_none()
    if favorite is None:
        raise ResourceNotFoundError("Favorite not found.")
    await db.delete(favorite)
    await db.commit()


async def list_favorites(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(Favorite, Game)
        .join(Game, Game.id == Favorite.game_id)
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
    )
    return result.all()


async def list_history(db: AsyncSession, user_id: int, limit: int, offset: int):
    total_result = await db.execute(
        select(func.count()).select_from(GameHistory).where(GameHistory.user_id == user_id)
    )
    total = total_result.scalar_one()

    result = await db.execute(
        select(GameHistory, Game)
        .join(Game, Game.id == GameHistory.game_id)
        .where(GameHistory.user_id == user_id)
        .order_by(GameHistory.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.all(), total
