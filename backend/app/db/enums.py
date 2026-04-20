from __future__ import annotations

import enum


class UserRole(str, enum.Enum):
    super_admin = "super_admin"
    school_admin = "school_admin"


class SchoolStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class TeacherStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    opted_out = "opted_out"


class TopicStatus(str, enum.Enum):
    scheduled = "scheduled"
    sent = "sent"
    content_missing = "content_missing"


class ContentStatus(str, enum.Enum):
    pending_review = "pending_review"
    approved = "approved"
    rejected = "rejected"
    archived = "archived"


class ScheduledJobType(str, enum.Enum):
    video = "video"
    reminder = "reminder"
    assessment = "assessment"


class ScheduledJobStatus(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    failed = "failed"
    skipped = "skipped"


class EngagementEventType(str, enum.Enum):
    sent = "sent"
    read = "read"
    assessment_started = "assessment_started"
    assessment_completed = "assessment_completed"
    opted_out = "opted_out"
    failed = "failed"

