from __future__ import annotations

import signal
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.config import settings
from app.errors import register_exception_handlers
from app.health import check_database, check_redis
from app.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_startup", extra={"extra": {"environment": settings.environment}})
    yield
    logger.info("app_shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=settings.cors_max_age_seconds,
    )

    register_exception_handlers(app)

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["x-frame-options"] = "DENY"
        response.headers["referrer-policy"] = "strict-origin-when-cross-origin"
        response.headers["permissions-policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["content-security-policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self' http://localhost:5173 http://localhost:8001"
        if request.url.scheme == "https":
            response.headers["strict-transport-security"] = "max-age=63072000; includeSubDomains"
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "request_complete",
            extra={
                "extra": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response

    @app.middleware("http")
    async def body_size_middleware(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.body_size_limit_bytes:
            return JSONResponse(
                status_code=413,
                content={"success": False, "error": "Request body too large", "code": "BODY_TOO_LARGE"},
            )
        return await call_next(request)

    @app.get("/health")
    def health(response: Response) -> dict:
        db_ok = check_database()
        redis_ok = check_redis()
        all_ok = db_ok and redis_ok
        if not all_ok:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "ok" if all_ok else "degraded",
            "checks": {"database": db_ok, "redis": redis_ok},
            "version": settings.app_version,
        }

    app.include_router(api_router)
    return app


app = create_app()


def _handle_fatal_process_event(name: str):
    def _handler(*_args):
        logger.error(f"{name}_received")

    return _handler


signal.signal(signal.SIGINT, _handle_fatal_process_event("sigint"))
signal.signal(signal.SIGTERM, _handle_fatal_process_event("sigterm"))

