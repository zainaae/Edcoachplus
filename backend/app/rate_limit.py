from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, status
from starlette.requests import Request

from app.config import settings


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, *, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.time()
        window_start = now - window_seconds
        q = self._hits[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
            )
        q.append(now)


limiter = InMemoryRateLimiter()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def enforce_auth_rate_limit(request: Request) -> None:
    key = f"auth:{_client_ip(request)}"
    limiter.check(
        key=key,
        max_requests=settings.auth_rate_limit_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )


def enforce_api_rate_limit(request: Request) -> None:
    key = f"api:{_client_ip(request)}:{request.url.path}"
    limiter.check(
        key=key,
        max_requests=settings.api_rate_limit_requests,
        window_seconds=settings.api_rate_limit_window_seconds,
    )

