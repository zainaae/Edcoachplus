"""Idempotent demo seed for EdCoach+.

Creates a dogfood dataset: a super admin, a school, a school admin,
teachers, a curriculum with upcoming topics, content items linked as
primary, and an assessment. Safe to run repeatedly against Postgres.

Usage:
    python -m app.scripts.seed_demo
"""

from __future__ import annotations

from datetime import date, timedelta, time

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.enums import ContentStatus, TeacherStatus, TopicStatus, UserRole
from app.models.models import (
    Assessment,
    ContentItem,
    Curriculum,
    School,
    SubjectAssignment,
    Teacher,
    Topic,
    TopicContentItem,
    User,
)

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin"
SCHOOL_ADMIN_EMAIL = "school.admin@example.com"
SCHOOL_ADMIN_PASSWORD = "admin"

DEMO_SCHOOL_NAME = "Demo Model High School"
DEMO_SUBJECT = "Mathematics"
DEMO_GRADE = "9"

TEACHER_ROWS = [
    ("Ayesha Khan", "+923001000001"),
    ("Bilal Ahmed", "+923001000002"),
    ("Fatima Noor", "+923001000003"),
    ("Usman Tariq", "+923001000004"),
]

TOPIC_ROWS = [
    ("Quadratic Equations", "Introduction to quadratic equations and roots"),
    ("Linear Inequalities", "Solving linear inequalities on a number line"),
    ("Graphs of Functions", "Plotting linear and quadratic graphs"),
]

CONTENT_ROWS = [
    ("Quadratic Equations", "Quadratic Equations - Lesson Video", "https://cdn.example.com/math/quadratics.mp4"),
    ("Linear Inequalities", "Linear Inequalities - Lesson Video", "https://cdn.example.com/math/inequalities.mp4"),
]

ASSESSMENT_QUESTIONS = [
    {"index": 0, "text": "Solve: x^2 - 9 = 0", "options": ["3", "9", "-3", "3 and -3"], "answer": 3},
    {"index": 1, "text": "The axis of symmetry of y = x^2 is:", "options": ["y-axis", "x-axis", "y = 1", "x = 1"], "answer": 0},
    {"index": 2, "text": "How many real roots does x^2 + 1 = 0 have?", "options": ["0", "1", "2", "infinite"], "answer": 0},
]


def _get_or_create_user(
    db, *, email: str, name: str, role: str, school_id: int | None, password: str
) -> User:
    user = db.query(User).filter(User.email == email).first()
    if user:
        return user
    user = User(
        name=name,
        email=email,
        role=role,
        school_id=school_id,
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def run() -> None:
    with SessionLocal() as db:
        school = db.query(School).filter(School.name == DEMO_SCHOOL_NAME).first()
        if not school:
            school = School(
                name=DEMO_SCHOOL_NAME,
                city="Karachi",
                board_type="federal",
                timezone="Asia/Karachi",
                send_time=time(7, 0),
                lead_days=2,
                status="active",
            )
            db.add(school)
            db.flush()

        admin = _get_or_create_user(
            db,
            email=ADMIN_EMAIL,
            name="Demo Super Admin",
            role=UserRole.super_admin.value,
            school_id=None,
            password=ADMIN_PASSWORD,
        )
        _get_or_create_user(
            db,
            email=SCHOOL_ADMIN_EMAIL,
            name="Demo School Admin",
            role=UserRole.school_admin.value,
            school_id=school.id,
            password=SCHOOL_ADMIN_PASSWORD,
        )

        teachers: dict[str, Teacher] = {}
        for name, phone in TEACHER_ROWS:
            teacher = db.query(Teacher).filter(Teacher.phone == phone).first()
            if not teacher:
                teacher = Teacher(
                    name=name,
                    phone=phone,
                    school_id=school.id,
                    status=TeacherStatus.active.value,
                )
                db.add(teacher)
                db.flush()
            teachers[name] = teacher

        curriculum = db.query(Curriculum).filter(
            Curriculum.school_id == school.id,
            Curriculum.subject == DEMO_SUBJECT,
            Curriculum.grade == DEMO_GRADE,
        ).first()
        if not curriculum:
            curriculum = Curriculum(
                school_id=school.id,
                subject=DEMO_SUBJECT,
                grade=DEMO_GRADE,
                academic_year="2026",
                status="active",
            )
            db.add(curriculum)
            db.flush()

        topics: dict[str, Topic] = {}
        for i, (title, description) in enumerate(TOPIC_ROWS):
            topic = db.query(Topic).filter(
                Topic.curriculum_id == curriculum.id, Topic.title == title
            ).first()
            if not topic:
                topic = Topic(
                    curriculum_id=curriculum.id,
                    title=title,
                    description=description,
                    teach_date=date.today() + timedelta(days=1 + i),
                    week_number=i + 1,
                    status=TopicStatus.content_missing.value,
                )
                db.add(topic)
                db.flush()
            topics[title] = topic

        for topic_title, title, url in CONTENT_ROWS:
            topic = topics[topic_title]
            content = db.query(ContentItem).filter(ContentItem.video_url == url).first()
            if not content:
                content = ContentItem(
                    title=title,
                    subject_tags=[DEMO_SUBJECT],
                    grade_tags=[DEMO_GRADE],
                    language="en",
                    video_url=url,
                    status=ContentStatus.approved.value,
                    uploaded_by=admin.id,
                )
                db.add(content)
                db.flush()
            link = db.query(TopicContentItem).filter(
                TopicContentItem.topic_id == topic.id,
                TopicContentItem.content_item_id == content.id,
            ).first()
            if not link:
                db.add(
                    TopicContentItem(
                        topic_id=topic.id,
                        content_item_id=content.id,
                        is_primary=True,
                        display_order=0,
                    )
                )

        for teacher in teachers.values():
            assignment = db.query(SubjectAssignment).filter(
                SubjectAssignment.teacher_id == teacher.id,
                SubjectAssignment.curriculum_id == curriculum.id,
            ).first()
            if not assignment:
                db.add(SubjectAssignment(teacher_id=teacher.id, curriculum_id=curriculum.id))

        first_topic = topics[TOPIC_ROWS[0][0]]
        assessment = db.query(Assessment).filter(Assessment.topic_id == first_topic.id).first()
        if not assessment:
            db.add(
                Assessment(
                    topic_id=first_topic.id,
                    created_by=admin.id,
                    questions=ASSESSMENT_QUESTIONS,
                )
            )

        db.commit()

    print(
        f"Seeded: school '{DEMO_SCHOOL_NAME}', super admin {ADMIN_EMAIL}, "
        f"school admin {SCHOOL_ADMIN_EMAIL}, {len(TEACHER_ROWS)} teachers, "
        f"curriculum {DEMO_SUBJECT} {DEMO_GRADE}, topics, content, assessment."
    )


if __name__ == "__main__":
    run()
