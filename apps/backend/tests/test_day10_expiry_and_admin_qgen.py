import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.admin_assessment import get_question_gen_dep
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Chapter, Concept, Notification, Subject, TopicDoubt, User
from app.services.gemini_service import GeneratedQuestionResult

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


class MockAIQuestionGenerator:
    def __init__(self) -> None:
        self.calls = []

    def generate_questions(
        self,
        subject_name: str,
        chapter_title: str,
        concept_title: str,
        grounding_text: str,
        question_type: str,
        difficulty: str,
        count: int,
    ) -> GeneratedQuestionResult:
        self.calls.append((subject_name, chapter_title, concept_title, question_type, difficulty, count))
        items = []
        for i in range(count):
            items.append(
                {
                    "prompt": f"AI Generated Q{i+1} for {concept_title}: Which factorization is prime?",
                    "options": [
                        {"option_label": "A", "option_text": "2 x 3 x 5", "is_correct": True},
                        {"option_label": "B", "option_text": "4 x 15", "is_correct": False},
                        {"option_label": "C", "option_text": "6 x 5", "is_correct": False},
                        {"option_label": "D", "option_text": "1 x 30", "is_correct": False},
                    ],
                    "numeric_answer": None,
                    "short_solution": "Prime factorization uses only prime bases: 2 x 3 x 5 = 30.",
                    "marks": 1.0,
                }
            )
        return GeneratedQuestionResult(
            questions=items,
            model="gemini-3.1-flash-lite-mock",
            token_usage={"prompt_tokens": 110, "candidates_tokens": 95, "total_tokens": 205},
        )


@pytest.fixture()
def day10_env():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    mock_qgen = MockAIQuestionGenerator()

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
            gemini_question_gen_api_key="mock-qgen-key",
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings
    app.dependency_overrides[get_question_gen_dep] = lambda: mock_qgen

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
            math_ch = db.query(Chapter).filter(Chapter.subject_id == math.id).first()
            math_c1 = db.query(Concept).filter(Concept.chapter_id == math_ch.id).order_by(Concept.order_index).first()
            math_id, math_c1_id = str(math.id), str(math_c1.id)

        t1 = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Ananya Sharma", "subject_expertise": ["Mathematics"]},
        ).json()
        s1 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student1@perc.edu",
                "full_name": "Aarav Verma",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math_id],
            },
        ).json()
        s2 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student2@perc.edu",
                "full_name": "Riya Singh",
                "class_id": cls_id,
                "academic_year": "2026-2027",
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
                "academic_year": "2026-2027",
            },
        )

        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "mock_qgen": mock_qgen,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t1['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s1['user_id']))}"},
            "other_student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s2['user_id']))}"},
            "math_c1_id": math_c1_id,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_doubt_3hour_expiry_after_reply_or_mark_read(day10_env):
    client = day10_env["client"]
    SessionLocal = day10_env["SessionLocal"]
    teacher_hdr = day10_env["teacher_hdr"]
    student_hdr = day10_env["student_hdr"]
    other_hdr = day10_env["other_student_hdr"]

    # Create two doubts
    d1 = client.post(
        "/api/v1/student/doubts",
        headers=student_hdr,
        json={"concept_id": day10_env["math_c1_id"], "doubt_text": "Doubt 1: will expire 3h after reply"},
    ).json()
    d2 = client.post(
        "/api/v1/student/doubts",
        headers=student_hdr,
        json={"concept_id": day10_env["math_c1_id"], "doubt_text": "Doubt 2: will expire 3h after mark read"},
    ).json()

    # Teacher replies to d1 -> still visible to both Student and Teacher (< 3h)
    ans = client.post(
        f"/api/v1/teacher/doubts/{d1['id']}/answer",
        headers=teacher_hdr,
        json={"answer_text": "Prime factors are unique up to order."},
    )
    assert ans.status_code == 200
    assert any(x["id"] == d1["id"] for x in client.get("/api/v1/student/doubts", headers=student_hdr).json())
    assert any(x["id"] == d1["id"] for x in client.get("/api/v1/teacher/doubts", headers=teacher_hdr).json())

    # Student marks d2 read; other student cannot mark it read (403)
    assert client.post(f"/api/v1/student/doubts/{d2['id']}/read", headers=other_hdr).status_code == 403
    r_d2 = client.post(f"/api/v1/student/doubts/{d2['id']}/read", headers=student_hdr)
    assert r_d2.status_code == 200 and r_d2.json()["student_read_at"] is not None

    # Age d1 answered_at past 3 hours & mark student notification read > 3 hours
    expired_ts = datetime.now(timezone.utc) - timedelta(hours=3, minutes=5)
    with SessionLocal() as db:
        row1 = db.get(TopicDoubt, uuid.UUID(d1["id"]))
        row1.answered_at = expired_ts
        notif = db.scalar(select(Notification).where(Notification.type == "doubt_answered"))
        assert notif is not None
        notif.is_read = True
        notif.updated_at = expired_ts
        db.commit()

    # d1 disappears from both Student & Teacher active queues (<3h d2 remains); d1 row is soft-expired, not deleted
    stu_doubts = client.get("/api/v1/student/doubts", headers=student_hdr).json()
    tea_doubts = client.get("/api/v1/teacher/doubts", headers=teacher_hdr).json()
    assert [x["id"] for x in stu_doubts] == [d2["id"]]
    assert [x["id"] for x in tea_doubts] == [d2["id"]]
    assert not any(n["type"] == "doubt_answered" for n in client.get("/api/v1/notifications", headers=student_hdr).json())

    # Age d2 student_read_at past 3 hours -> disappears from both active queues while preserved for Admin
    with SessionLocal() as db:
        preserved_d1 = db.get(TopicDoubt, uuid.UUID(d1["id"]))
        assert preserved_d1 is not None and preserved_d1.expired_at is not None
        row2 = db.get(TopicDoubt, uuid.UUID(d2["id"]))
        row2.student_read_at = expired_ts
        db.commit()

    assert client.get("/api/v1/student/doubts", headers=student_hdr).json() == []
    assert client.get("/api/v1/teacher/doubts", headers=teacher_hdr).json() == []
    with SessionLocal() as db:
        preserved_d2 = db.get(TopicDoubt, uuid.UUID(d2["id"]))
        assert preserved_d2 is not None and preserved_d2.expired_at is not None

    # After 24h from student_read_at, d2 is permanently deleted from server/admin view
    purge_ts = datetime.now(timezone.utc) - timedelta(hours=24, minutes=5)
    with SessionLocal() as db:
        row2 = db.get(TopicDoubt, uuid.UUID(d2["id"]))
        row2.student_read_at = purge_ts
        db.commit()

    admin_hdr = day10_env["admin_hdr"]
    admin_ids = [x["id"] for x in client.get("/api/v1/admin/doubts", headers=admin_hdr).json()]
    assert d2["id"] not in admin_ids
    assert client.get(f"/api/v1/admin/doubts/{d2['id']}", headers=admin_hdr).status_code == 404
    assert d1["id"] in admin_ids  # unread d1 remains preserved until read + 24h
    with SessionLocal() as db:
        assert db.get(TopicDoubt, uuid.UUID(d2["id"])) is None


def test_admin_only_ai_question_generator(day10_env):
    client = day10_env["client"]
    admin_hdr = day10_env["admin_hdr"]
    teacher_hdr = day10_env["teacher_hdr"]
    student_hdr = day10_env["student_hdr"]
    mock_qgen: MockAIQuestionGenerator = day10_env["mock_qgen"]

    payload = {
        "concept_id": day10_env["math_c1_id"],
        "question_type": "mcq",
        "difficulty": "medium",
        "count": 2,
        "save_to_bank": True,
    }

    # Strictly Admin-only: Teachers and Students are denied (403)
    assert client.post("/api/v1/admin/questions/ai-generate", headers=teacher_hdr, json=payload).status_code == 403
    assert client.post("/api/v1/admin/questions/ai-generate", headers=student_hdr, json=payload).status_code == 403

    # Admin generates & saves MCQ questions with options and short solutions
    res = client.post("/api/v1/admin/questions/ai-generate", headers=admin_hdr, json=payload)
    assert res.status_code == 201
    body = res.json()
    assert body["questions_generated"] == 2
    assert body["questions_saved"] == 2
    assert len(mock_qgen.calls) == 1
    first_q = body["items"][0]
    assert len(first_q["options"]) == 4
    assert sum(1 for o in first_q["options"] if o["is_correct"]) == 1
    assert "Prime factorization" in first_q["explanation"]

    # Saved questions are immediately persisted in Admin Question Bank
    bank = client.get(f"/api/v1/admin/questions?concept_id={day10_env['math_c1_id']}", headers=admin_hdr).json()
    assert len(bank) >= 2
