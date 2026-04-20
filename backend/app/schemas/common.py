from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiMeta(BaseModel):
    page: int
    page_size: int
    total: int


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    meta: ApiMeta | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    code: str | None = None
    request_id: str | None = None

