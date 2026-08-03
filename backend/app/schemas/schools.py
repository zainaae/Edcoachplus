from datetime import time

from pydantic import BaseModel


class SchoolCreate(BaseModel):
    name: str
    city: str | None = None
    board_type: str | None = None
    timezone: str = "Asia/Karachi"
    send_time: time = time(7, 0)
    lead_days: int = 2


class SchoolOut(BaseModel):
    id: int
    name: str
    city: str | None
    board_type: str | None
    timezone: str
    send_time: time
    lead_days: int
    status: str

