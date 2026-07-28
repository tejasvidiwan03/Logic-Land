from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HistoryItemOut(BaseModel):
    id: int
    game_id: int
    title: str
    kind: str
    action: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HistoryListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItemOut]
