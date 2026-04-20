from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db import models
from app.api.deps import get_current_user, oauth2_scheme
from app.rate_limit import enforce_auth_rate_limit
from app.schemas.auth import LogoutPayload, MePayload, TokenPayload
from app.schemas.common import SuccessResponse
from app.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.token_store import blocklist


router = APIRouter()


@router.post("/login", response_model=SuccessResponse[TokenPayload])
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> SuccessResponse[TokenPayload]:
    enforce_auth_rate_limit(request)
    stmt = select(models.User).where(models.User.email == form.username)
    user = db.scalar(stmt)
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    access = create_access_token(subject=str(user.id), role=user.role.value, school_id=user.school_id)
    refresh = create_refresh_token(subject=str(user.id))
    return SuccessResponse(data=TokenPayload(access_token=access, refresh_token=refresh))


@router.get("/me", response_model=SuccessResponse[MePayload])
def me(current_user: models.User = Depends(get_current_user)) -> SuccessResponse[MePayload]:
    return SuccessResponse(
        data=MePayload(
            id=current_user.id,
            name=current_user.name,
            email=current_user.email,
            role=current_user.role.value,
            school_id=current_user.school_id,
        )
    )


@router.post("/logout", response_model=SuccessResponse[LogoutPayload])
def logout(token: str = Depends(oauth2_scheme)) -> SuccessResponse[LogoutPayload]:
    try:
        payload = decode_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    exp = payload.get("exp")
    jti = payload.get("jti")
    if exp and jti:
        expires_at_epoch = int(exp) if isinstance(exp, int) else int(datetime.now(timezone.utc).timestamp())
        blocklist.revoke(str(jti), expires_at_epoch)
    return SuccessResponse(data=LogoutPayload())

