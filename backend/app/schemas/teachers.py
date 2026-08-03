from pydantic import BaseModel


class TeacherCreate(BaseModel):
    name: str
    phone: str
    school_id: int


class TeacherOut(BaseModel):
    id: int
    name: str
    phone: str
    school_id: int
    status: str

