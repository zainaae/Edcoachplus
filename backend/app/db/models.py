from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.db.enums import (
    ContentStatus,
    EngagementEventType,
    SchoolStatus,
    ScheduledJobStatus,
    ScheduledJobType,
    TeacherStatus,
    TopicStatus,
    UserRole,
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class School(Base, TimestampMixin):
    __tablename__ = "schools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str | None] = mapped_column(String(100))
    board_type: Mapped[str | None] = mapped_column(String(100))
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Karachi")
    send_time: Mapped[str] = mapped_column(String(8), nullable=False, default="07:00")  # HH:MM
    lead_days: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    status: Mapped[SchoolStatus] = mapped_column(Enum(SchoolStatus), nullable=False, default=SchoolStatus.active)

    users: Mapped[list["User"]] = relationship(back_populates="school")
    teachers: Mapped[list["Teacher"]] = relationship(back_populates="school")
    curricula: Mapped[list["Curriculum"]] = relationship(back_populates="school")


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    school_id: Mapped[int | None] = mapped_column(ForeignKey("schools.id", ondelete="SET NULL"))

    school: Mapped[School | None] = relationship(back_populates="users")


class Teacher(Base, TimestampMixin):
    __tablename__ = "teachers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[TeacherStatus] = mapped_column(Enum(TeacherStatus), nullable=False, default=TeacherStatus.active)

    school: Mapped[School] = relationship(back_populates="teachers")
    subject_assignments: Mapped[list["SubjectAssignment"]] = relationship(back_populates="teacher")
    engagement_logs: Mapped[list["EngagementLog"]] = relationship(back_populates="teacher")


class Curriculum(Base, TimestampMixin):
    __tablename__ = "curricula"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    grade: Mapped[str] = mapped_column(String(32), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(16), nullable=False, default="2026")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")

    school: Mapped[School] = relationship(back_populates="curricula")
    topics: Mapped[list["Topic"]] = relationship(back_populates="curriculum", cascade="all, delete-orphan")
    assignments: Mapped[list["SubjectAssignment"]] = relationship(back_populates="curriculum")

    __table_args__ = (Index("ix_curricula_school_subject_grade", "school_id", "subject", "grade", unique=True),)


class SubjectAssignment(Base, TimestampMixin):
    __tablename__ = "subject_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    curriculum_id: Mapped[int] = mapped_column(ForeignKey("curricula.id", ondelete="CASCADE"), nullable=False, index=True)

    teacher: Mapped[Teacher] = relationship(back_populates="subject_assignments")
    curriculum: Mapped[Curriculum] = relationship(back_populates="assignments")

    __table_args__ = (Index("ix_subject_assignments_teacher_curriculum", "teacher_id", "curriculum_id", unique=True),)


class Topic(Base, TimestampMixin):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    curriculum_id: Mapped[int] = mapped_column(ForeignKey("curricula.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    teach_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[TopicStatus] = mapped_column(Enum(TopicStatus), nullable=False, default=TopicStatus.content_missing)

    curriculum: Mapped[Curriculum] = relationship(back_populates="topics")
    topic_content_items: Mapped[list["TopicContentItem"]] = relationship(back_populates="topic", cascade="all, delete-orphan")
    assessment: Mapped["Assessment | None"] = relationship(back_populates="topic", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (Index("ix_topics_curriculum_title", "curriculum_id", "title", unique=True),)


class ContentItem(Base, TimestampMixin):
    __tablename__ = "content_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_tags: Mapped[list[str]] = mapped_column(ARRAY(String(50)), nullable=False, default=list)
    grade_tags: Mapped[list[str]] = mapped_column(ARRAY(String(32)), nullable=False, default=list)
    language: Mapped[str] = mapped_column(String(32), nullable=False, default="en")
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    video_url: Mapped[str] = mapped_column(Text, nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[ContentStatus] = mapped_column(Enum(ContentStatus), nullable=False, default=ContentStatus.pending_review)

    topic_links: Mapped[list["TopicContentItem"]] = relationship(back_populates="content_item")


class TopicContentItem(Base, TimestampMixin):
    __tablename__ = "topic_content_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    content_item_id: Mapped[int] = mapped_column(ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    topic: Mapped[Topic] = relationship(back_populates="topic_content_items")
    content_item: Mapped[ContentItem] = relationship(back_populates="topic_links")

    __table_args__ = (
        Index("ix_topic_content_items_topic_content", "topic_id", "content_item_id", unique=True),
        Index("ix_topic_content_items_primary_per_topic", "topic_id", unique=True, postgresql_where=(is_primary.is_(True))),
    )


class Assessment(Base, TimestampMixin):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    questions: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    topic: Mapped[Topic] = relationship(back_populates="assessment")
    responses: Mapped[list["AssessmentResponse"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")


class AssessmentResponse(Base, TimestampMixin):
    __tablename__ = "assessment_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    answers: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    score: Mapped[int | None] = mapped_column(Integer)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assessment: Mapped[Assessment] = relationship(back_populates="responses")

    __table_args__ = (Index("ix_assessment_responses_assessment_teacher_attempt", "assessment_id", "teacher_id", "attempt_number", unique=True),)


class EngagementLog(Base, TimestampMixin):
    __tablename__ = "engagement_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    content_item_id: Mapped[int | None] = mapped_column(ForeignKey("content_items.id", ondelete="SET NULL"), index=True)
    event_type: Mapped[EngagementEventType] = mapped_column(Enum(EngagementEventType), nullable=False, index=True)
    event_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    teacher: Mapped[Teacher] = relationship(back_populates="engagement_logs")


class ScheduledJob(Base, TimestampMixin):
    __tablename__ = "scheduled_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    job_type: Mapped[ScheduledJobType] = mapped_column(Enum(ScheduledJobType), nullable=False, index=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[ScheduledJobStatus] = mapped_column(Enum(ScheduledJobStatus), nullable=False, default=ScheduledJobStatus.pending, index=True)
    error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("ix_scheduled_jobs_dedupe", "topic_id", "teacher_id", "job_type", unique=True),
    )

