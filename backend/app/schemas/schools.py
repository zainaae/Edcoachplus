from __future__ import annotations

from pydantic import BaseModel, Field


class SchoolOut(BaseModel):
    id: int
    name: str
    city: str | None = None
    board_type: str | None = None
    timezone: str
    send_time: str
    lead_days: int
    status: str


class SchoolListQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

