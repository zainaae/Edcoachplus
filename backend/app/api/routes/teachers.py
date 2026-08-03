from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Teacher, User
from app.schemas.teachers import TeacherCreate, TeacherOut

router = APIRouter()


@router.post("", response_model=TeacherOut)
def create_teacher(payload: TeacherCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "super_admin" and user.school_id != payload.school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    teacher = Teacher(name=payload.name, phone=payload.phone, school_id=payload.school_id)
    db.add(teacher)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Teacher phone already exists")
    db.refresh(teacher)
    return teacher


@router.get("", response_model=list[TeacherOut])
def list_teachers(db: Session = Depends(get_db), user: User = Depends(get_current_user), school_id: int | None = None):
    if user.role != "super_admin":
        stmt = select(Teacher).where(Teacher.school_id == user.school_id)
    else:
        stmt = select(Teacher)
        if school_id:
            stmt = stmt.where(Teacher.school_id == school_id)
    return list(db.scalars(stmt).all())

