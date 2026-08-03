from fastapi import APIRouter

from app.api.routes import auth, schools, teachers, whatsapp_webhook

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(schools.router, prefix="/schools", tags=["schools"])
api_router.include_router(teachers.router, prefix="/teachers", tags=["teachers"])
api_router.include_router(whatsapp_webhook.router, prefix="/whatsapp", tags=["whatsapp"])

