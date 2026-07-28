"""Import every model so SQLAlchemy's mapper registry knows about all of
them (and their relationships) before `Base.metadata.create_all` runs."""
from app.models.user import User
from app.models.game import Game
from app.models.prompt_log import PromptLog
from app.models.game_history import GameHistory
from app.models.favorite import Favorite

__all__ = ["User", "Game", "PromptLog", "GameHistory", "Favorite"]
