from __future__ import annotations

from pydantic import BaseModel, EmailStr


class TokenPayload(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class MePayload(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    school_id: int | None


class LogoutPayload(BaseModel):
    logged_out: bool = True

