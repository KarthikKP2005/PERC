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
def dynamic_env():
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
        db.add(User(id=admin_id, email="admin@perc.edu", full_name="Admin User", role="admin"))
        db.commit()

    with TestClient(app) as client:
        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "admin_hdr": {"Authorization": f"Bearer {_token(admin_id)}"},
        }

    app.dependency_overrides.clear()


def test_dynamic_subject_lifecycle_and_empty_states(dynamic_env):
    client: TestClient = dynamic_env["client"]
    SessionLocal = dynamic_env["SessionLocal"]
    admin_hdr = dynamic_env["admin_hdr"]

    # 1. Empty institutional state before any classes or subjects
    empty_overview = client.get("/api/v1/admin/overview", headers=admin_hdr)
    assert empty_overview.status_code == 200
    assert empty_overview.json()["active_subjects_count"] == 0
    assert empty_overview.json()["subject_summaries"] == []

    empty_ana = client.get("/api/v1/admin/analytics/overview", headers=admin_hdr)
    assert empty_ana.status_code == 200
    assert empty_ana.json()["subject_analytics"] == []

    # 2. Create Class 10 + Class 9 (for cross-class guard testing), init CBSE Maths & Science
    cls10 = client.post(
        "/api/v1/admin/classes",
        headers=admin_hdr,
        json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
    ).json()
    cls9 = client.post(
        "/api/v1/admin/classes",
        headers=admin_hdr,
        json={"name": "Class 9", "board": "CBSE", "academic_year": "2026-2027"},
    ).json()
    client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls10['id']}", headers=admin_hdr)

    base_subjects = client.get(f"/api/v1/admin/subjects?class_id={cls10['id']}", headers=admin_hdr).json()
    math = next(s for s in base_subjects if s["code"] == "MATH-10")
    sci = next(s for s in base_subjects if s["code"] == "SCI-10")

    # 3. Create Teacher, Student (enrolled in Maths & Science), and linked Parent
    teacher = client.post(
        "/api/v1/admin/teachers",
        headers=admin_hdr,
        json={
            "email": "teacher@perc.edu",
            "full_name": "Meera Nair",
            "subject_expertise": ["Mathematics", "English"],
        },
    ).json()
    student = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "student@perc.edu",
            "full_name": "Rohan Kumar",
            "class_id": cls10["id"],
            "academic_year": "2026-2027",
            "subject_ids": [math["id"], sci["id"]],
            "parent": {
                "email": "parent@perc.edu",
                "full_name": "Kavita Kumar",
                "phone": "+919876543210",
                "relationship": "mother",
            },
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

    with SessionLocal() as db:
        parent_uid = db.query(User).filter(User.email == "parent@perc.edu").one().id

    teacher_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"}
    student_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"}
    parent_hdr = {"Authorization": f"Bearer {_token(parent_uid)}"}

    # 4. Create a completely new subject under Class 10 + a Class 9 subject
    eng_res = client.post(
        "/api/v1/admin/subjects",
        headers=admin_hdr,
        json={
            "class_id": cls10["id"],
            "name": "English Literature",
            "code": "ENG-10",
            "description": "CBSE Class 10 English",
        },
    )
    assert eng_res.status_code == 201
    eng = eng_res.json()

    cls9_subj = client.post(
        "/api/v1/admin/subjects",
        headers=admin_hdr,
        json={"class_id": cls9["id"], "name": "Foundation Math", "code": "MATH-9"},
    ).json()

    # Cross-class subject enrollment & allocation must fail cleanly with 400
    bad_stu_map = client.post(
        "/api/v1/admin/allocations/student-subject",
        headers=admin_hdr,
        json={"student_id": student["student_id"], "subject_id": cls9_subj["id"], "academic_year": "2026-2027"},
    )
    assert bad_stu_map.status_code == 400
    bad_t_alloc = client.post(
        "/api/v1/admin/allocations/teacher-student",
        headers=admin_hdr,
        json={
            "teacher_id": teacher["teacher_id"],
            "student_id": student["student_id"],
            "subject_id": cls9_subj["id"],
            "academic_year": "2026-2027",
        },
    )
    assert bad_t_alloc.status_code == 400

    # 5. Verify newly created empty subject (0 chapters, 0 enrollments) appears cleanly in Admin Overview & Analytics
    ov_after_create = client.get("/api/v1/admin/overview", headers=admin_hdr).json()
    assert ov_after_create["active_subjects_count"] == 4
    eng_summary = next(s for s in ov_after_create["subject_summaries"] if s["subject_id"] == eng["id"])
    assert eng_summary["chapters_count"] == 0
    assert eng_summary["enrolled_students_count"] == 0

    ana_empty = client.get("/api/v1/admin/analytics/overview", headers=admin_hdr).json()
    eng_ana = next(s for s in ana_empty["subject_analytics"] if s["subject_id"] == eng["id"])
    assert eng_ana["chapters_count"] == 0
    assert eng_ana["avg_accuracy_pct"] is None

    # 6. Assign Teacher and allocate Student to ENG-10
    assert (
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": teacher["teacher_id"],
                "student_id": student["student_id"],
                "subject_id": eng["id"],
                "academic_year": "2026-2027",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/admin/allocations/student-subject",
            headers=admin_hdr,
            json={
                "student_id": student["student_id"],
                "subject_id": eng["id"],
                "academic_year": "2026-2027",
            },
        ).status_code
        == 201
    )

    # 7. Verify ENG-10 (still with 0 chapters) propagates cleanly across Teacher, Student, Parent
    t_bundle_empty = client.get("/api/v1/teacher/academic", headers=teacher_hdr).json()
    assert [s["code"] for s in t_bundle_empty["subjects"]] == ["ENG-10", "MATH-10"]

    s_overview_empty = client.get("/api/v1/student/overview", headers=student_hdr).json()
    assert s_overview_empty["assigned_subjects_count"] == 3

    s_prog_empty = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    assert [sp["subject_name"] for sp in s_prog_empty["subject_performance"]] == [
        "English Literature",
        "Mathematics",
        "Science",
    ]
    eng_perf_empty = next(sp for sp in s_prog_empty["subject_performance"] if sp["subject_id"] == eng["id"])
    assert eng_perf_empty["total_core_concepts"] == 0
    assert eng_perf_empty["accuracy_pct"] is None

    p_detail_empty = client.get(f"/api/v1/parent/children/{student['student_id']}/progress", headers=parent_hdr).json()
    assert len(p_detail_empty["subject_performance"]) == 3

    # 8. Add Chapter & Concept under ENG-10 + Questions (no Gemini calls)
    eng_ch = client.post(
        "/api/v1/admin/chapters",
        headers=admin_hdr,
        json={
            "subject_id": eng["id"],
            "chapter_number": 1,
            "title": "A Letter to God",
            "glimpse": "Story about faith and irony.",
            "learning_objectives": ["Understand theme and character motivation"],
            "is_published": True,
        },
    ).json()

    eng_concept = client.post(
        "/api/v1/admin/concepts",
        headers=admin_hdr,
        json={
            "chapter_id": eng_ch["id"],
            "order_index": 1,
            "title": "Lencho's Faith & Irony",
            "simple_explanation": "Lencho writes to God after hail destroys his crop.",
            "detailed_explanation": "Detailed literary analysis of Lencho's letter.",
            "quick_revision_notes": "Remember the postmaster's role.",
            "syllabus_status": "active",
        },
    ).json()

    created_qs = []
    for idx in range(5):
        q_res = client.post(
            "/api/v1/admin/questions",
            headers=admin_hdr,
            json={
                "concept_id": eng_concept["id"],
                "question_type": "mcq",
                "difficulty": "easy",
                "prompt": f"ENG Question {idx + 1}: Who sent the money to Lencho?",
                "correct_answer": {"option": "A"},
                "explanation": "The postmaster collected and sent the money.",
                "marks": 1,
                "options": [
                    {"option_label": "A", "option_text": "Postmaster and staff", "is_correct": True, "order_index": 1},
                    {"option_label": "B", "option_text": "Mayor", "is_correct": False, "order_index": 2},
                ],
            },
        )
        assert q_res.status_code == 201
        created_qs.append(q_res.json())

    # 9. Verify Teacher questions include subject_id/subject_name and teacher can create an ENG-10 Weekly Test
    t_questions = client.get(f"/api/v1/teacher/questions?subject_id={eng['id']}", headers=teacher_hdr).json()
    assert len(t_questions) == 5
    assert all(q["subject_id"] == eng["id"] and q["subject_name"] == "English Literature" for q in t_questions)

    t_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": eng["id"],
            "chapter_id": eng_ch["id"],
            "title": "English Weekly Test 1",
            "test_type": "weekly",
            "duration_minutes": 15,
            "questions": [
                {"question_id": created_qs[0]["id"], "order_index": 1, "marks": 1},
                {"question_id": created_qs[1]["id"], "order_index": 2, "marks": 1},
            ],
        },
    )
    assert t_test.status_code == 201
    assert t_test.json()["subject_name"] == "English Literature"

    # 10. Student studies concept, practices all 5 questions, analytics updates ENG-10 without touching MATH-10/SCI-10
    s_ch_detail = client.get(f"/api/v1/student/chapters/{eng_ch['id']}", headers=student_hdr)
    assert s_ch_detail.status_code == 200
    assert s_ch_detail.json()["subject_name"] == "English Literature"

    for q in created_qs:
        opt_a = next(o for o in q["options"] if o["is_correct"])
        ans_res = client.post(
            "/api/v1/student/practice/submit",
            headers=student_hdr,
            json={
                "question_id": q["id"],
                "selected_option_id": opt_a["id"],
                "time_taken_seconds": 12,
            },
        )
        assert ans_res.status_code == 201
        assert ans_res.json()["is_correct"] is True

    s_prog_after = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    eng_perf_after = next(sp for sp in s_prog_after["subject_performance"] if sp["subject_id"] == eng["id"])
    math_perf_after = next(sp for sp in s_prog_after["subject_performance"] if sp["subject_id"] == math["id"])
    assert eng_perf_after["accuracy_pct"] == 100.0
    assert eng_perf_after["mastered_concepts"] == 1
    assert math_perf_after["attempted_questions"] == 0
    assert math_perf_after["accuracy_pct"] is None

    # 11. Weekly report & Parent view reflect the new subject + intact Maths/Science
    rep = client.post("/api/v1/admin/reports/generate-weekly", headers=admin_hdr)
    assert rep.status_code == 200
    p_detail_after = client.get(f"/api/v1/parent/children/{student['student_id']}/progress", headers=parent_hdr).json()
    assert "Lencho's Faith & Irony" in p_detail_after["strong_concepts"]
    p_eng = next(sp for sp in p_detail_after["subject_performance"] if sp["subject_id"] == eng["id"])
    assert p_eng["accuracy_pct"] == 100.0

    # 12. Existing Maths & Science syllabus remains intact
    math_chapters = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
    sci_chapters = client.get(f"/api/v1/admin/chapters?subject_id={sci['id']}", headers=admin_hdr).json()
    assert math_chapters[0]["title"] == "Real Numbers"
    assert sci_chapters[0]["title"] == "Chemical Reactions and Equations"
