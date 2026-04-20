from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import auth, schools


api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(schools.router, prefix="/schools", tags=["schools"])

