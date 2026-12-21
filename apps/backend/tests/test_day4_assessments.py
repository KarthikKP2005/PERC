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
from app.models import User

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def assessment_env():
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

        q_seed = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)
        assert q_seed.status_code == 200
        assert q_seed.json()["questions_created"] == 32

        # Idempotent re-seed
        q_reseed = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)
        assert q_reseed.json()["questions_created"] == 0

        subjects = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjects if s["code"] == "MATH-10")
        science = next(s for s in subjects if s["code"] == "SCI-10")

        math_ch = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()[0]
        sci_ch = client.get(f"/api/v1/admin/chapters?subject_id={science['id']}", headers=admin_hdr).json()[0]
        math_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={math_ch['id']}", headers=admin_hdr).json()
        sci_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={sci_ch['id']}", headers=admin_hdr).json()

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Math Teacher", "subject_expertise": ["Mathematics"]},
        ).json()
        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student@perc.edu",
                "full_name": "Aarav",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"]],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": teacher["teacher_id"],
                "student_id": student["student_id"],
                "subject_id": math["id"],
                "academic_year": "2026-2027",
            },
        )

        yield {
            "client": client,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"},
            "math": math,
            "science": science,
            "math_ch": math_ch,
            "math_concepts": math_concepts,
            "sci_concepts": sci_concepts,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_practice_arena_no_answer_leakage_and_immediate_evaluation(assessment_env):
    client = assessment_env["client"]
    student_hdr = assessment_env["student_hdr"]
    math_c1 = assessment_env["math_concepts"][0]
    sci_c1 = assessment_env["sci_concepts"][0]

    # Unenrolled Science practice blocked
    assert client.get(f"/api/v1/student/practice/concepts/{sci_c1['id']}", headers=student_hdr).status_code == 403

    # Fetch practice questions for Math Concept 1 -> verify no answer key leakage
    q_res = client.get(f"/api/v1/student/practice/concepts/{math_c1['id']}", headers=student_hdr)
    assert q_res.status_code == 200
    questions = q_res.json()
    assert len(questions) == 4

    for q in questions:
        assert "correct_answer" not in q
        assert "explanation" not in q
        for opt in q["options"]:
            assert "is_correct" not in opt

    mcq = next(q for q in questions if q["question_type"] == "mcq" and q["difficulty"] == "easy")
    opt_a = next(o for o in mcq["options"] if o["option_label"] == "A")
    sub_mcq = client.post(
        "/api/v1/student/practice/submit",
        headers=student_hdr,
        json={"question_id": mcq["id"], "selected_option_id": opt_a["id"], "time_taken_seconds": 18},
    )
    assert sub_mcq.status_code == 201
    fb_mcq = sub_mcq.json()
    assert fb_mcq["is_correct"] is True
    assert fb_mcq["marks_awarded"] == mcq["marks"]
    assert fb_mcq["explanation"]
    # Minimum attempt threshold (5) must hold -> insufficient_data after 1 attempt
    assert fb_mcq["concept_mastery_status"] == "insufficient_data"

    # Numerical question evaluation
    num_q = next(q for q in questions if q["question_type"] == "numerical" and q["difficulty"] == "medium")
    sub_num = client.post(
        "/api/v1/student/practice/submit",
        headers=student_hdr,
        json={"question_id": num_q["id"], "answer_text": "2", "time_taken_seconds": 25},
    )
    assert sub_num.status_code == 201
    assert sub_num.json()["is_correct"] is True


def test_weekly_test_lifecycle_auto_and_subjective_evaluation(assessment_env):
    client = assessment_env["client"]
    teacher_hdr = assessment_env["teacher_hdr"]
    student_hdr = assessment_env["student_hdr"]
    math = assessment_env["math"]
    science = assessment_env["science"]
    math_ch = assessment_env["math_ch"]

    # Teacher fetches assigned Math questions (16 questions across 4 Real Numbers concepts)
    t_questions = client.get(f"/api/v1/teacher/questions?subject_id={math['id']}", headers=teacher_hdr).json()
    assert len(t_questions) == 16

    # Teacher blocked from fetching unassigned Science questions
    assert (
        client.get(f"/api/v1/teacher/questions?subject_id={science['id']}", headers=teacher_hdr).status_code == 403
    )

    mcq_q = next(q for q in t_questions if q["question_type"] == "mcq" and q["difficulty"] == "easy")
    num_q = next(q for q in t_questions if q["question_type"] == "numerical" and q["difficulty"] == "easy")
    subj_q = next(q for q in t_questions if q["question_type"] == "subjective")

    # Teacher creates a Weekly Test with MCQ + Numerical + Subjective
    test_res = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": math["id"],
            "chapter_id": math_ch["id"],
            "title": "Real Numbers Weekly Test 1",
            "test_type": "weekly",
            "duration_minutes": 20,
            "status": "published",
            "questions": [
                {"question_id": mcq_q["id"], "order_index": 1, "marks": 1.0},
                {"question_id": num_q["id"], "order_index": 2, "marks": 1.0},
                {"question_id": subj_q["id"], "order_index": 3, "marks": 3.0},
            ],
        },
    )
    assert test_res.status_code == 201
    test = test_res.json()
    assert test["total_marks"] == 5.0

    # Student lists tests & starts test (resuming returns same attempt_id)
    s_tests = client.get("/api/v1/student/tests", headers=student_hdr).json()
    assert len(s_tests) == 1
    start_1 = client.post(f"/api/v1/student/tests/{test['id']}/start", headers=student_hdr)
    assert start_1.status_code == 200
    attempt_id = start_1.json()["attempt_id"]
    start_2 = client.post(f"/api/v1/student/tests/{test['id']}/start", headers=student_hdr)
    assert start_2.json()["attempt_id"] == attempt_id

    # Verify student test payload hides correct answers
    for q in start_1.json()["questions"]:
        assert "correct_answer" not in q
        for opt in q["options"]:
            assert "is_correct" not in opt

    # Student submits: MCQ right, Numerical wrong, Subjective text
    mcq_correct_opt = next(o for o in mcq_q["options"] if o["is_correct"])
    submit_res = client.post(
        f"/api/v1/student/tests/attempts/{attempt_id}/submit",
        headers=student_hdr,
        json={
            "answers": [
                {"question_id": mcq_q["id"], "selected_option_id": mcq_correct_opt["id"], "time_taken_seconds": 15},
                {"question_id": num_q["id"], "answer_text": "999", "time_taken_seconds": 20},
                {"question_id": subj_q["id"], "answer_text": "Assume rational a/b and isolate sqrt(5).", "time_taken_seconds": 90},
            ]
        },
    )
    assert submit_res.status_code == 200
    sub_body = submit_res.json()
    assert sub_body["status"] == "pending_review"
    assert sub_body["total_score"] == 1.0
    assert sub_body["accuracy_pct"] == 50.0

    # Duplicate submission blocked
    assert (
        client.post(
            f"/api/v1/student/tests/attempts/{attempt_id}/submit",
            headers=student_hdr,
            json={"answers": []},
        ).status_code
        == 409
    )

    # Teacher views attempts and evaluates subjective question
    attempts = client.get(f"/api/v1/teacher/tests/{test['id']}/attempts", headers=teacher_hdr).json()
    assert len(attempts) == 1
    assert attempts[0]["pending_subjective_count"] == 1

    eval_res = client.post(
        f"/api/v1/teacher/attempts/{attempt_id}/evaluate",
        headers=teacher_hdr,
        json={
            "grades": [
                {
                    "question_id": subj_q["id"],
                    "marks_awarded": 3.0,
                    "is_correct": True,
                    "feedback_note": "Clear contradiction proof.",
                }
            ]
        },
    )
    assert eval_res.status_code == 200
    eval_body = eval_res.json()
    assert eval_body["status"] == "evaluated"
    assert eval_body["total_score"] == 4.0
    assert eval_body["accuracy_pct"] == 66.67

    # Student retrieves evaluated review with feedback note
    review = client.get(f"/api/v1/student/tests/attempts/{attempt_id}", headers=student_hdr).json()
    assert review["total_score"] == 4.0
    subj_ans = next(a for a in review["answers"] if a["question_id"] == subj_q["id"])
    assert subj_ans["feedback_note"] == "Clear contradiction proof."
