from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import School, User
from app.schemas.schools import SchoolCreate, SchoolOut

router = APIRouter()


@router.post("", response_model=SchoolOut)
def create_school(payload: SchoolCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    school = School(
        name=payload.name,
        city=payload.city,
        board_type=payload.board_type,
        timezone=payload.timezone,
        send_time=payload.send_time,
        lead_days=payload.lead_days,
    )
    db.add(school)
    db.commit()
    db.refresh(school)
    return school


@router.get("", response_model=list[SchoolOut])
def list_schools(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "super_admin":
        stmt = select(School).where(School.id == user.school_id)
    else:
        stmt = select(School)
    return list(db.scalars(stmt).all())

