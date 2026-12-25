import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Chapter, Concept, Subject, User

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def doubt_env():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_settings():
        return Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite://",
            supabase_jwt_secret=TEST_JWT_SECRET,
            supabase_jwt_audience="authenticated",
            min_attempts_for_classification=5,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    admin_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(User(id=admin_id, email="admin@perc.edu", full_name="Admin", role="admin"))
        db.commit()

    with TestClient(app) as client:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        cls_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()["id"]
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls_id}", headers=admin_hdr)

        with SessionLocal() as db:
            math = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls_id), Subject.code == "MATH-10").first()
            sci = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls_id), Subject.code == "SCI-10").first()
            math_ch = db.query(Chapter).filter(Chapter.subject_id == math.id).first()
            sci_ch = db.query(Chapter).filter(Chapter.subject_id == sci.id).first()
            math_c1 = db.query(Concept).filter(Concept.chapter_id == math_ch.id).order_by(Concept.order_index).first()
            sci_c1 = db.query(Concept).filter(Concept.chapter_id == sci_ch.id).order_by(Concept.order_index).first()
            math_id, sci_id = str(math.id), str(sci.id)
            math_c1_id, sci_c1_id = str(math_c1.id), str(sci_c1.id)

        t1 = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Ananya Sharma", "subject_expertise": ["Mathematics"]},
        ).json()
        t_other = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "other.teacher@perc.edu", "full_name": "Other Teacher", "subject_expertise": ["Science"]},
        ).json()
        s1 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student@perc.edu",
                "full_name": "Aarav Verma",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math_id],
                "parent": {"email": "parent@perc.edu", "full_name": "Rajesh Verma", "phone": "+919876543210", "relationship": "father"},
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": t1["teacher_id"],
                "student_id": s1["student_id"],
                "subject_id": math_id,
                "academic_year": "2026-2027",
            },
        )

        with SessionLocal() as db:
            p_user = db.query(User).filter(User.email == "parent@perc.edu").first()
            p_uid = p_user.id

        yield {
            "client": client,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t1['user_id']))}"},
            "other_teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t_other['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s1['user_id']))}"},
            "parent_hdr": {"Authorization": f"Bearer {_token(p_uid)}"},
            "student_id": s1["student_id"],
            "math_c1_id": math_c1_id,
            "sci_c1_id": sci_c1_id,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_topic_doubt_clearance_and_reminder_notifications(doubt_env):
    client = doubt_env["client"]
    admin_hdr = doubt_env["admin_hdr"]
    teacher_hdr = doubt_env["teacher_hdr"]
    other_teacher_hdr = doubt_env["other_teacher_hdr"]
    student_hdr = doubt_env["student_hdr"]
    parent_hdr = doubt_env["parent_hdr"]

    # 1. Student cannot post doubt on unenrolled subject concept
    unauth_doubt = client.post(
        "/api/v1/student/doubts",
        headers=student_hdr,
        json={"concept_id": doubt_env["sci_c1_id"], "doubt_text": "Why balance H2 + O2?"},
    )
    assert unauth_doubt.status_code == 403

    # 2. Student posts doubt on enrolled Mathematics concept -> notifies assigned teacher
    d_res = client.post(
        "/api/v1/student/doubts",
        headers=student_hdr,
        json={
            "concept_id": doubt_env["math_c1_id"],
            "doubt_text": "How do we guarantee unique prime exponent order?",
        },
    )
    assert d_res.status_code == 201
    doubt = d_res.json()
    assert doubt["status"] == "open"

    teacher_notifs = client.get("/api/v1/notifications", headers=teacher_hdr).json()
    assert any(n["type"] == "new_topic_doubt" for n in teacher_notifs)

    # 3. Unassigned teacher cannot list or answer student's doubt
    assert client.get("/api/v1/teacher/doubts", headers=other_teacher_hdr).json() == []
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt['id']}/answer",
            headers=other_teacher_hdr,
            json={"answer_text": "Unauthorized answer"},
        ).status_code
        == 403
    )

    # 4. Assigned teacher answers doubt -> notifies student; Admin sees it in doubt clearance table
    ans_res = client.post(
        f"/api/v1/teacher/doubts/{doubt['id']}/answer",
        headers=teacher_hdr,
        json={"answer_text": "Order prime factors ascending (2 < 3 < 5...); uniqueness holds up to ordering."},
    )
    assert ans_res.status_code == 200
    assert ans_res.json()["status"] == "answered"
    assert "uniqueness" in ans_res.json()["teacher_answer"]

    admin_doubts = client.get("/api/v1/admin/doubts", headers=admin_hdr).json()
    assert len(admin_doubts) == 1 and admin_doubts[0]["status"] == "answered"

    # 5. Teacher dispatches reminder notification -> arrives in Student & Parent notifications + mark read isolation
    rem_res = client.post(
        "/api/v1/teacher/reminders",
        headers=teacher_hdr,
        json={
            "student_id": doubt_env["student_id"],
            "title": "Revise Fundamental Theorem",
            "message": "Complete 5 practice variations tonight.",
            "concept_id": doubt_env["math_c1_id"],
            "notify_parent": True,
        },
    )
    assert rem_res.status_code == 201
    stu_notifs = client.get("/api/v1/notifications", headers=student_hdr).json()
    assert any(n["type"] == "doubt_answered" for n in stu_notifs)
    rem_notif = next(n for n in stu_notifs if n["type"] == "teacher_reminder")
    assert rem_notif["is_read"] is False

    # Other user cannot mark student's notification read
    assert (
        client.post(f"/api/v1/notifications/{rem_notif['id']}/read", headers=teacher_hdr).status_code
        == 403
    )
    read_ok = client.post(f"/api/v1/notifications/{rem_notif['id']}/read", headers=student_hdr)
    assert read_ok.status_code == 200 and read_ok.json()["is_read"] is True

    parent_notifs = client.get("/api/v1/notifications", headers=parent_hdr).json()
    assert any(n["type"] == "parent_reminder" for n in parent_notifs)
