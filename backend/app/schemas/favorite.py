from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FavoriteOut(BaseModel):
    id: int
    game_id: int
    title: str
    kind: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
