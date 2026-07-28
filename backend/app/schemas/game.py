from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GenerateGameRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=500, description="Plain-English game description")


class GameOut(BaseModel):
    id: int
    title: str
    prompt: str
    kind: str
    html_code: str
    token_count: int
    response_time_ms: int
    is_favorite: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GameListItem(BaseModel):
    id: int
    title: str
    kind: str
    is_favorite: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GameListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[GameListItem]
