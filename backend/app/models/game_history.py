from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class GameHistory(Base):
    """Every time a game is generated or reopened/replayed, we log it here
    so the frontend can render a 'recent activity' feed distinct from the
    canonical Games table."""

    __tablename__ = "game_history"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), index=True, nullable=False)

    action: Mapped[str] = mapped_column(String(20), default="generated")  # generated | replayed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="history_entries")
    game = relationship("Game", back_populates="history_entries")

    def __repr__(self) -> str:
        return f"<GameHistory id={self.id} game_id={self.game_id} action={self.action}>"
