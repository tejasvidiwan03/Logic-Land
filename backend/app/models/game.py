from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Game(Base):
    """A generated, validated, playable mini-game. Every saved row here
    passed the validation engine."""

    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(50), default="Collector")  # Collector | Platformer
    html_code: Mapped[str] = mapped_column(Text, nullable=False)

    model_used: Mapped[str] = mapped_column(String(80), default="gemini-1.5-flash")
    token_count: Mapped[int] = mapped_column(default=0)
    response_time_ms: Mapped[int] = mapped_column(default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="games")
    history_entries = relationship("GameHistory", back_populates="game", cascade="all, delete-orphan")
    favorited_by = relationship("Favorite", back_populates="game", cascade="all, delete-orphan")
    prompt_logs = relationship("PromptLog", back_populates="game")

    def __repr__(self) -> str:
        return f"<Game id={self.id} title={self.title!r}>"
