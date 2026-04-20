from __future__ import annotations

import time

import redis

from app.config import settings


class TokenBlocklist:
    def __init__(self) -> None:
        self._memory: dict[str, float] = {}
        self._redis = redis.Redis.from_url(settings.redis_url, decode_responses=True)

    def _cleanup(self) -> None:
        now = time.time()
        expired = [key for key, value in self._memory.items() if value <= now]
        for key in expired:
            self._memory.pop(key, None)

    def revoke(self, jti: str, expires_at_epoch: int) -> None:
        ttl = max(1, expires_at_epoch - int(time.time()))
        key = f"revoked:{jti}"
        try:
            self._redis.setex(key, ttl, "1")
            return
        except redis.RedisError:
            # Fallback keeps local single-instance safety if redis is unavailable.
            self._memory[jti] = time.time() + ttl
            self._cleanup()

    def is_revoked(self, jti: str) -> bool:
        key = f"revoked:{jti}"
        try:
            return self._redis.exists(key) == 1
        except redis.RedisError:
            self._cleanup()
            return jti in self._memory

    def is_redis_healthy(self) -> bool:
        try:
            return bool(self._redis.ping())
        except redis.RedisError:
            return False


blocklist = TokenBlocklist()

