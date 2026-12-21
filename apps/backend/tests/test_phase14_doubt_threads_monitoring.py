import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Chapter, Concept, Subject, TopicDoubt, TopicDoubtMessage, User

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def phase14_env():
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
        db.add(User(id=admin_id, email="admin14@perc.edu", full_name="Admin User", role="admin"))
        db.commit()

    with TestClient(app) as client:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        cls_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-27"},
        ).json()["id"]
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls_id}", headers=admin_hdr)

        with SessionLocal() as db:
            math = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls_id), Subject.code == "MATH-10").first()
            sci = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls_id), Subject.code == "SCI-10").first()
            math_ch = db.query(Chapter).filter(Chapter.subject_id == math.id).first()
            math_c1 = db.query(Concept).filter(Concept.chapter_id == math_ch.id).order_by(Concept.order_index).first()
            math_id, sci_id = str(math.id), str(sci.id)
            math_ch_id, math_c1_id = str(math_ch.id), str(math_c1.id)

        t1 = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher14@perc.edu", "full_name": "Ananya Sharma", "subject_expertise": ["Mathematics"]},
        ).json()
        t_other = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "unassigned.teacher14@perc.edu", "full_name": "Unassigned Teacher", "subject_expertise": ["Science"]},
        ).json()
        s1 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "stu14_1@perc.edu",
                "full_name": "Aarav Verma",
                "class_id": cls_id,
                "academic_year": "2026-27",
                "education_board": "CBSE",
                "subject_ids": [math_id, sci_id],
            },
        ).json()
        s2 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "stu14_2@perc.edu",
                "full_name": "Diya Nair",
                "class_id": cls_id,
                "academic_year": "2026-27",
                "education_board": "ICSE",
                "subject_ids": [math_id],
            },
        ).json()

        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": t1["teacher_id"],
                "student_id": s1["student_id"],
                "subject_id": math_id,
                "academic_year": "2026-27",
            },
        )

        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "admin_hdr": admin_hdr,
            "teacher_id": t1["teacher_id"],
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t1['user_id']))}"},
            "other_teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t_other['user_id']))}"},
            "student_id": s1["student_id"],
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s1['user_id']))}"},
            "other_student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s2['user_id']))}"},
            "math_id": math_id,
            "math_ch_id": math_ch_id,
            "math_c1_id": math_c1_id,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_complete_doubt_conversation_thread_rbac_and_anti_impersonation(phase14_env):
    client: TestClient = phase14_env["client"]
    SessionLocal = phase14_env["SessionLocal"]
    admin_hdr = phase14_env["admin_hdr"]
    teacher_hdr = phase14_env["teacher_hdr"]
    other_teacher_hdr = phase14_env["other_teacher_hdr"]
    student_hdr = phase14_env["student_hdr"]
    other_student_hdr = phase14_env["other_student_hdr"]

    # 1. Student creates a doubt
    create_res = client.post(
        "/api/v1/student/doubts",
        headers=student_hdr,
        json={"concept_id": phase14_env["math_c1_id"], "doubt_text": "Why does prime order not matter?"},
    )
    assert create_res.status_code == 201, create_res.text
    d = create_res.json()
    doubt_id = d["id"]
    assert d["origin_type"] == "direct"
    assert d["assigned_teacher_name"] == "Ananya Sharma"
    assert len(d["messages"]) == 1
    assert d["messages"][0]["is_initial_doubt"] is True
    assert d["messages"][0]["sender_role"] == "student"

    # Initial doubt is NOT duplicated into topic_doubt_messages
    with SessionLocal() as db:
        assert len(db.scalars(select(TopicDoubtMessage).where(TopicDoubtMessage.doubt_id == uuid.UUID(doubt_id))).all()) == 0

    # 2. Assigned teacher replies
    r1 = client.post(
        f"/api/v1/teacher/doubts/{doubt_id}/answer",
        headers=teacher_hdr,
        json={"answer_text": "Because multiplication is commutative."},
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["status"] == "answered"
    assert r1.json()["message_count"] == 2

    # 3. Student sends a follow-up message
    f1 = client.post(
        f"/api/v1/student/doubts/{doubt_id}/messages",
        headers=student_hdr,
        json={"message_text": "Can you show an example with 60?"},
    )
    assert f1.status_code == 200, f1.text
    assert f1.json()["status"] == "open"
    assert f1.json()["message_count"] == 3

    # 4. Teacher replies again
    r2 = client.post(
        f"/api/v1/teacher/doubts/{doubt_id}/messages",
        headers=teacher_hdr,
        json={"message_text": "Sure: 60 = 2 * 2 * 3 * 5 regardless of factor order."},
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["status"] == "answered"
    thread = r2.json()["messages"]

    # 5. Messages returned in chronological order
    assert len(thread) == 4
    assert [m["sender_role"] for m in thread] == ["student", "teacher", "student", "teacher"]
    assert thread[0]["message_text"] == "Why does prime order not matter?"
    assert thread[1]["message_text"] == "Because multiplication is commutative."
    assert thread[2]["message_text"] == "Can you show an example with 60?"
    assert thread[3]["message_text"] == "Sure: 60 = 2 * 2 * 3 * 5 regardless of factor order."
    timestamps = [datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")) for m in thread]
    assert timestamps == sorted(timestamps)

    # 6. Student cannot access or reply to another student's doubt
    assert client.get(f"/api/v1/student/doubts/{doubt_id}", headers=other_student_hdr).status_code == 403
    assert (
        client.post(
            f"/api/v1/student/doubts/{doubt_id}/messages",
            headers=other_student_hdr,
            json={"message_text": "Sneaky follow-up"},
        ).status_code
        == 403
    )

    # 7. Teacher cannot access or reply to an unassigned student's doubt
    assert client.get("/api/v1/teacher/doubts", headers=other_teacher_hdr).json() == []
    assert client.get(f"/api/v1/teacher/doubts/{doubt_id}", headers=other_teacher_hdr).status_code == 403
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt_id}/messages",
            headers=other_teacher_hdr,
            json={"message_text": "Unauthorized teacher reply"},
        ).status_code
        == 403
    )

    # 8. Teacher cannot impersonate a student (both endpoint RBAC and payload spoofing rejected)
    assert (
        client.post(
            f"/api/v1/student/doubts/{doubt_id}/messages",
            headers=teacher_hdr,
            json={"message_text": "Pretending to be student"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt_id}/messages",
            headers=teacher_hdr,
            json={"message_text": "Spoof attempt", "sender_role": "student"},
        ).status_code
        == 422
    )

    # 9. Student cannot impersonate a teacher (both endpoint RBAC and payload spoofing rejected)
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt_id}/messages",
            headers=student_hdr,
            json={"message_text": "Pretending to be teacher"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt_id}/answer",
            headers=student_hdr,
            json={"answer_text": "Self-answering"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/student/doubts/{doubt_id}/messages",
            headers=student_hdr,
            json={"message_text": "Spoof attempt", "sender_role": "teacher"},
        ).status_code
        == 422
    )

    # 10 & 11. Admin can inspect complete thread and cannot modify/send messages via monitoring or role APIs
    admin_list = client.get("/api/v1/admin/doubts", headers=admin_hdr)
    assert admin_list.status_code == 200
    assert len(admin_list.json()) == 1
    assert admin_list.json()[0]["message_count"] == 4

    admin_detail = client.get(f"/api/v1/admin/doubts/{doubt_id}", headers=admin_hdr)
    assert admin_detail.status_code == 200
    assert len(admin_detail.json()["messages"]) == 4

    assert client.post(
        f"/api/v1/admin/doubts/{doubt_id}/messages",
        headers=admin_hdr,
        json={"message_text": "Admin message attempt"},
    ).status_code in (404, 405)
    assert client.delete(f"/api/v1/admin/doubts/{doubt_id}", headers=admin_hdr).status_code in (404, 405)
    assert (
        client.post(
            f"/api/v1/teacher/doubts/{doubt_id}/messages",
            headers=admin_hdr,
            json={"message_text": "Admin acting as teacher"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/student/doubts/{doubt_id}/messages",
            headers=admin_hdr,
            json={"message_text": "Admin acting as student"},
        ).status_code
        == 403
    )

    # Teacher resolves doubt cleanly
    res_doubt = client.post(f"/api/v1/teacher/doubts/{doubt_id}/resolve", headers=teacher_hdr)
    assert res_doubt.status_code == 200
    assert res_doubt.json()["status"] == "resolved"
    assert res_doubt.json()["resolved_at"] is not None
    assert res_doubt.json()["resolved_by_name"] == "Ananya Sharma"


def test_soft_expiry_preserves_history_ai_escalation_and_legacy_single_answer(phase14_env):
    client: TestClient = phase14_env["client"]
    SessionLocal = phase14_env["SessionLocal"]
    admin_hdr = phase14_env["admin_hdr"]
    teacher_hdr = phase14_env["teacher_hdr"]
    student_hdr = phase14_env["student_hdr"]

    # 15. AI-escalated doubt retains its source reference without invoking Gemini API
    ai_sess = client.post(
        "/api/v1/student/ai-doubt/sessions",
        headers=student_hdr,
        json={
            "subject_id": phase14_env["math_id"],
            "chapter_id": phase14_env["math_ch_id"],
            "concept_id": phase14_env["math_c1_id"],
            "title": "Irrationality & FTA Session",
        },
    )
    assert ai_sess.status_code == 201, ai_sess.text
    ai_session_id = ai_sess.json()["session"]["id"]

    esc_res = client.post(
        f"/api/v1/student/ai-doubt/sessions/{ai_session_id}/escalate",
        headers=student_hdr,
        json={"concept_id": phase14_env["math_c1_id"], "doubt_text": "Still confused on prime power exponents."},
    )
    assert esc_res.status_code == 201, esc_res.text
    esc = esc_res.json()
    assert esc["origin_type"] == "ai_escalation"
    assert esc["ai_session_id"] == ai_session_id
    assert esc["ai_session_title"] == "Irrationality & FTA Session"
    assert esc["escalated_at"] is not None

    # Teacher answers & student follows up before 3-hour expiry
    client.post(
        f"/api/v1/teacher/doubts/{esc['id']}/answer",
        headers=teacher_hdr,
        json={"answer_text": "Check the exponent of 2 in the denominator."},
    )
    client.post(
        f"/api/v1/student/doubts/{esc['id']}/messages",
        headers=student_hdr,
        json={"message_text": "Got it, thank you!"},
    )
    client.post(
        f"/api/v1/teacher/doubts/{esc['id']}/answer",
        headers=teacher_hdr,
        json={"answer_text": "You are welcome, keep practicing!", "mark_resolved": True},
    )

    # 12. Age past 3 hours -> disappears from Student & Teacher active queues
    expired_ts = datetime.now(timezone.utc) - timedelta(hours=3, minutes=5)
    with SessionLocal() as db:
        row = db.get(TopicDoubt, uuid.UUID(esc["id"]))
        row.answered_at = expired_ts
        row.resolved_at = expired_ts
        db.commit()

    assert client.get("/api/v1/student/doubts", headers=student_hdr).json() == []
    assert client.get("/api/v1/teacher/doubts", headers=teacher_hdr).json() == []
    assert client.get(f"/api/v1/student/doubts/{esc['id']}", headers=student_hdr).status_code == 404
    assert client.get(f"/api/v1/teacher/doubts/{esc['id']}", headers=teacher_hdr).status_code == 404

    # 13 & 14. Expired doubts + complete historical messages remain visible to Admin indefinitely
    admin_expired = client.get("/api/v1/admin/doubts?origin_type=ai_escalation&visibility=expired", headers=admin_hdr)
    assert admin_expired.status_code == 200
    assert len(admin_expired.json()) == 1
    item = admin_expired.json()[0]
    assert item["is_expired"] is True
    assert item["expired_at"] is not None
    assert item["origin_type"] == "ai_escalation"
    assert item["ai_session_id"] == ai_session_id
    assert item["message_count"] == 4
    assert [m["sender_role"] for m in item["messages"]] == ["student", "teacher", "student", "teacher"]

    # 16. Legacy single-answer doubt (no rows in topic_doubt_messages) remains readable with synthesized answer
    with SessionLocal() as db:
        legacy = TopicDoubt(
            student_id=uuid.UUID(phase14_env["student_id"]),
            subject_id=uuid.UUID(phase14_env["math_id"]),
            chapter_id=uuid.UUID(phase14_env["math_ch_id"]),
            concept_id=uuid.UUID(phase14_env["math_c1_id"]),
            doubt_text="Legacy pre-migration question?",
            status="answered",
            teacher_answer="Legacy single teacher answer.",
            answered_by_teacher_id=uuid.UUID(phase14_env["teacher_id"]),
            answered_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        )
        db.add(legacy)
        db.commit()
        legacy_id = str(legacy.id)

    admin_legacy = client.get(f"/api/v1/admin/doubts/{legacy_id}", headers=admin_hdr)
    assert admin_legacy.status_code == 200
    leg_data = admin_legacy.json()
    assert leg_data["message_count"] == 2
    assert leg_data["messages"][0]["message_text"] == "Legacy pre-migration question?"
    assert leg_data["messages"][1]["sender_role"] == "teacher"
    assert leg_data["messages"][1]["message_text"] == "Legacy single teacher answer."
