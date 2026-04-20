from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_super_admin
from app.db.session import get_db
from app.db import models
from app.rate_limit import enforce_api_rate_limit
from app.schemas.common import ApiMeta, SuccessResponse
from app.schemas.schools import SchoolOut


router = APIRouter()


@router.get("", response_model=SuccessResponse[list[SchoolOut]], dependencies=[Depends(require_super_admin)])
def list_schools(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SuccessResponse[list[SchoolOut]]:
    enforce_api_rate_limit(request)
    total = db.scalar(select(func.count(models.School.id))) or 0
    offset = (page - 1) * page_size
    schools = db.scalars(
        select(models.School)
        .order_by(models.School.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()
    payload = [
        SchoolOut(
            id=school.id,
            name=school.name,
            city=school.city,
            board_type=school.board_type,
            timezone=school.timezone,
            send_time=school.send_time,
            lead_days=school.lead_days,
            status=school.status.value,
        )
        for school in schools
    ]
    return SuccessResponse(data=payload, meta=ApiMeta(page=page, page_size=page_size, total=int(total)))

