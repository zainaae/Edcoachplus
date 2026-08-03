from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.base_mixins import TimestampMixin
from app.models.enums import (
    ContentStatus,
    EngagementEventType,
    ScheduledJobStatus,
    ScheduledJobType,
    TeacherStatus,
    TopicStatus,
    UserRole,
)


class School(TimestampMixin, Base):
    __tablename__ = "schools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(120))
    board_type: Mapped[Optional[str]] = mapped_column(String(120))
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Karachi", nullable=False)
    send_time: Mapped[time] = mapped_column(Time, default=time(7, 0), nullable=False)
    lead_days: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)

    teachers: Mapped[list[Teacher]] = relationship(back_populates="school")
    curricula: Mapped[list[Curriculum]] = relationship(back_populates="school")
    users: Mapped[list[User]] = relationship(back_populates="school")


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    role: Mapped[UserRole] = mapped_column(String(32), default=UserRole.school_admin.value, nullable=False)
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id", ondelete="SET NULL"))

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    school: Mapped[Optional[School]] = relationship(back_populates="users")


class Teacher(TimestampMixin, Base):
    __tablename__ = "teachers"
    __table_args__ = (UniqueConstraint("phone", name="uq_teacher_phone"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[TeacherStatus] = mapped_column(String(24), default=TeacherStatus.active.value, nullable=False)

    employee_id: Mapped[Optional[str]] = mapped_column(String(64))
    department: Mapped[Optional[str]] = mapped_column(String(120))

    school: Mapped[School] = relationship(back_populates="teachers")
    subject_assignments: Mapped[list[SubjectAssignment]] = relationship(back_populates="teacher")
    engagement_logs: Mapped[list[EngagementLog]] = relationship(back_populates="teacher")
    assessment_responses: Mapped[list[AssessmentResponse]] = relationship(back_populates="teacher")


class Curriculum(TimestampMixin, Base):
    __tablename__ = "curricula"
    __table_args__ = (
        UniqueConstraint("school_id", "subject", "grade", "academic_year", name="uq_curriculum_scope"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    subject: Mapped[str] = mapped_column(String(120), nullable=False)
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(16), default="2026", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)

    school: Mapped[School] = relationship(back_populates="curricula")
    topics: Mapped[list[Topic]] = relationship(back_populates="curriculum", cascade="all, delete-orphan")
    subject_assignments: Mapped[list[SubjectAssignment]] = relationship(back_populates="curriculum")


class Topic(TimestampMixin, Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("curriculum_id", "title", name="uq_topic_title_per_curriculum"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    curriculum_id: Mapped[int] = mapped_column(ForeignKey("curricula.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    teach_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    week_number: Mapped[Optional[int]] = mapped_column(Integer)
    chapter_reference: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[TopicStatus] = mapped_column(String(24), default=TopicStatus.content_missing.value, nullable=False)

    curriculum: Mapped[Curriculum] = relationship(back_populates="topics")
    topic_content_items: Mapped[list[TopicContentItem]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )
    assessment: Mapped[Optional[Assessment]] = relationship(back_populates="topic", uselist=False)


class ContentItem(TimestampMixin, Base):
    __tablename__ = "content_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_tags: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    grade_tags: Mapped[list[str]] = mapped_column(ARRAY(String(32)), default=list, nullable=False)
    language: Mapped[str] = mapped_column(String(32), default="en", nullable=False)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    video_url: Mapped[str] = mapped_column(Text, nullable=False)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text)
    uploaded_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[ContentStatus] = mapped_column(String(24), default=ContentStatus.pending_review.value, nullable=False)

    topic_links: Mapped[list[TopicContentItem]] = relationship(back_populates="content_item")


class TopicContentItem(TimestampMixin, Base):
    __tablename__ = "topic_content_items"
    __table_args__ = (UniqueConstraint("topic_id", "content_item_id", name="uq_topic_content_link"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    content_item_id: Mapped[int] = mapped_column(ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    topic: Mapped[Topic] = relationship(back_populates="topic_content_items")
    content_item: Mapped[ContentItem] = relationship(back_populates="topic_links")


class Assessment(TimestampMixin, Base):
    __tablename__ = "assessments"
    __table_args__ = (UniqueConstraint("topic_id", name="uq_assessment_topic"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    topic: Mapped[Topic] = relationship(back_populates="assessment")
    responses: Mapped[list[AssessmentResponse]] = relationship(back_populates="assessment")


class AssessmentResponse(TimestampMixin, Base):
    __tablename__ = "assessment_responses"
    __table_args__ = (UniqueConstraint("assessment_id", "teacher_id", "attempt_number", name="uq_attempt"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    score: Mapped[Optional[int]] = mapped_column(Integer)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24), default="in_progress", nullable=False)  # completed|timed_out

    assessment: Mapped[Assessment] = relationship(back_populates="responses")
    teacher: Mapped[Teacher] = relationship(back_populates="assessment_responses")


class EngagementLog(Base):
    __tablename__ = "engagement_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    content_item_id: Mapped[Optional[int]] = mapped_column(ForeignKey("content_items.id", ondelete="SET NULL"))
    event_type: Mapped[EngagementEventType] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    teacher: Mapped[Optional[Teacher]] = relationship(back_populates="engagement_logs")


class ScheduledJob(Base):
    __tablename__ = "scheduled_jobs"
    __table_args__ = (
        UniqueConstraint("topic_id", "teacher_id", "job_type", name="uq_scheduled_job"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    job_type: Mapped[ScheduledJobType] = mapped_column(String(24), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    status: Mapped[ScheduledJobStatus] = mapped_column(String(24), default=ScheduledJobStatus.pending.value, nullable=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class SubjectAssignment(TimestampMixin, Base):
    __tablename__ = "subject_assignments"
    __table_args__ = (UniqueConstraint("teacher_id", "curriculum_id", name="uq_teacher_curriculum"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    curriculum_id: Mapped[int] = mapped_column(ForeignKey("curricula.id", ondelete="CASCADE"), nullable=False)

    teacher: Mapped[Teacher] = relationship(back_populates="subject_assignments")
    curriculum: Mapped[Curriculum] = relationship(back_populates="subject_assignments")

