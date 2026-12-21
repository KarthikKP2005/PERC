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
from app.models import (
    ParentProfile,
    Question,
    StudentAnswer,
    Subject,
    TestAttempt as AttemptModel,
    User,
)

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def phase13_env():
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
    parent_user_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(User(id=admin_id, email="admin13@perc.edu", full_name="Admin User", role="admin"))
        db.add(User(id=parent_user_id, email="parent13@perc.edu", full_name="Parent User", role="parent"))
        db.flush()
        db.add(ParentProfile(user_id=parent_user_id, occupation="Engineer"))
        db.commit()

    with TestClient(app) as client:
        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "admin_hdr": {"Authorization": f"Bearer {_token(admin_id)}"},
            "parent_hdr": {"Authorization": f"Bearer {_token(parent_user_id)}"},
        }

    app.dependency_overrides.clear()


def _bootstrap_academics(client: TestClient, admin_hdr: dict):
    cls_res = client.post(
        "/api/v1/admin/classes",
        headers=admin_hdr,
        json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-27", "is_active": True},
    )
    assert cls_res.status_code == 201, cls_res.text
    cls = cls_res.json()

    subj_res = client.post(
        "/api/v1/admin/subjects",
        headers=admin_hdr,
        json={"class_id": cls["id"], "name": "Mathematics", "code": "MATH10", "is_active": True},
    )
    assert subj_res.status_code == 201, subj_res.text
    subj = subj_res.json()

    ch_res = client.post(
        "/api/v1/admin/chapters",
        headers=admin_hdr,
        json={
            "subject_id": subj["id"],
            "chapter_number": 1,
            "title": "Real Numbers",
            "glimpse": "Number theory foundations",
            "learning_objectives": ["Understand FTA"],
            "is_published": True,
            "is_active": True,
        },
    )
    assert ch_res.status_code == 201, ch_res.text
    ch = ch_res.json()

    con_res = client.post(
        "/api/v1/admin/concepts",
        headers=admin_hdr,
        json={
            "chapter_id": ch["id"],
            "order_index": 1,
            "title": "Fundamental Theorem of Arithmetic",
            "simple_explanation": "Every composite number has unique prime factorization.",
            "detailed_explanation": "Detailed prime factorization theorem.",
            "examples": [{"title": "Factor 60", "steps": ["60 = 2^2 * 3 * 5"]}],
            "formulas_definitions": ["HCF * LCM = a * b"],
            "quick_revision_notes": "Unique prime factors.",
            "syllabus_status": "active",
            "is_active": True,
        },
    )
    assert con_res.status_code == 201, con_res.text
    con = con_res.json()

    t_res = client.post(
        "/api/v1/admin/teachers",
        headers=admin_hdr,
        json={
            "email": "teacher13@perc.edu",
            "full_name": "Teacher Thirteen",
            "subject_expertise": ["Mathematics"],
        },
    )
    assert t_res.status_code == 201, t_res.text
    teacher = t_res.json()
    teacher_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"}

    return {
        "cls": cls,
        "subj": subj,
        "ch": ch,
        "con": con,
        "teacher": teacher,
        "teacher_hdr": teacher_hdr,
    }


def test_student_education_board_creation_validation_and_teacher_visibility(phase13_env):
    client: TestClient = phase13_env["client"]
    admin_hdr = phase13_env["admin_hdr"]
    base = _bootstrap_academics(client, admin_hdr)
    cls_id = base["cls"]["id"]
    subj_id = base["subj"]["id"]
    teacher_id = base["teacher"]["teacher_id"]
    teacher_hdr = base["teacher_hdr"]

    # 1. CBSE
    cbse_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "cbse.stu@perc.edu",
            "full_name": "CBSE Student",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "CBSE",
            "other_board_name": "ShouldBeCleared",
            "subject_ids": [subj_id],
        },
    )
    assert cbse_res.status_code == 201, cbse_res.text
    assert cbse_res.json()["education_board"] == "CBSE"
    assert cbse_res.json()["other_board_name"] is None
    assert cbse_res.json()["board_display"] == "CBSE"

    # 2. ICSE
    icse_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "icse.stu@perc.edu",
            "full_name": "ICSE Student",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "ICSE",
            "subject_ids": [subj_id],
        },
    )
    assert icse_res.status_code == 201, icse_res.text
    assert icse_res.json()["education_board"] == "ICSE"
    assert icse_res.json()["other_board_name"] is None
    assert icse_res.json()["board_display"] == "ICSE"

    # 3. STATE_BOARD
    state_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "state.stu@perc.edu",
            "full_name": "State Student",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "STATE_BOARD",
            "subject_ids": [subj_id],
        },
    )
    assert state_res.status_code == 201, state_res.text
    assert state_res.json()["education_board"] == "STATE_BOARD"
    assert state_res.json()["other_board_name"] is None
    assert state_res.json()["board_display"] == "State Board"

    # 4. OTHER + custom name
    other_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "other.stu@perc.edu",
            "full_name": "Other Board Student",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "OTHER",
            "other_board_name": "IB MYP",
            "subject_ids": [subj_id],
        },
    )
    assert other_res.status_code == 201, other_res.text
    other_stu = other_res.json()
    assert other_stu["education_board"] == "OTHER"
    assert other_stu["other_board_name"] == "IB MYP"
    assert other_stu["board_display"] == "IB MYP"

    # 5. Reject OTHER without custom name
    missing_other = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "missing.other@perc.edu",
            "full_name": "Missing Custom",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "OTHER",
            "other_board_name": "   ",
            "subject_ids": [subj_id],
        },
    )
    assert missing_other.status_code == 422

    # 6. Reject invalid board value
    invalid_board = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "bad.board@perc.edu",
            "full_name": "Bad Board",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "CAMBRIDGE",
            "subject_ids": [subj_id],
        },
    )
    assert invalid_board.status_code == 422

    # Verify Admin listing and Teacher read-only visibility
    alloc = client.post(
        "/api/v1/admin/allocations/teacher-student",
        headers=admin_hdr,
        json={
            "teacher_id": teacher_id,
            "student_id": other_stu["student_id"],
            "subject_id": subj_id,
            "academic_year": "2026-27",
        },
    )
    assert alloc.status_code == 201, alloc.text

    teacher_students = client.get("/api/v1/teacher/students", headers=teacher_hdr)
    assert teacher_students.status_code == 200
    rows = teacher_students.json()
    assert len(rows) == 1
    assert rows[0]["education_board"] == "OTHER"
    assert rows[0]["other_board_name"] == "IB MYP"
    assert rows[0]["board_display"] == "IB MYP"

    # Teacher cannot update student board
    forbidden_patch = client.patch(
        f"/api/v1/admin/students/{other_stu['student_id']}",
        headers=teacher_hdr,
        json={"education_board": "CBSE"},
    )
    assert forbidden_patch.status_code == 403


def test_subject_and_question_archive_restore_and_historical_preservation(phase13_env):
    client: TestClient = phase13_env["client"]
    SessionLocal = phase13_env["SessionLocal"]
    admin_hdr = phase13_env["admin_hdr"]
    parent_hdr = phase13_env["parent_hdr"]

    base = _bootstrap_academics(client, admin_hdr)
    cls_id = base["cls"]["id"]
    math_subj = base["subj"]
    math_ch = base["ch"]
    math_con = base["con"]
    teacher_id = base["teacher"]["teacher_id"]
    teacher_hdr = base["teacher_hdr"]

    # Create a second active subject (Science) so student retains one active subject throughout
    sci_res = client.post(
        "/api/v1/admin/subjects",
        headers=admin_hdr,
        json={"class_id": cls_id, "name": "Science", "code": "SCI10", "is_active": True},
    )
    assert sci_res.status_code == 201
    sci_subj = sci_res.json()

    # Create 2 students: stu1 (enrolled in Math & Science) and stu2 (enrolled in Science only)
    s1_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "stu1@perc.edu",
            "full_name": "Student One",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "CBSE",
            "subject_ids": [math_subj["id"], sci_subj["id"]],
        },
    )
    assert s1_res.status_code == 201
    stu1 = s1_res.json()
    stu1_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(stu1['user_id']))}"}

    s2_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "stu2@perc.edu",
            "full_name": "Student Two",
            "class_id": cls_id,
            "academic_year": "2026-27",
            "education_board": "ICSE",
            "subject_ids": [sci_subj["id"]],
        },
    )
    assert s2_res.status_code == 201
    stu2 = s2_res.json()

    # Allocate teacher to stu1 for Mathematics
    alloc_res = client.post(
        "/api/v1/admin/allocations/teacher-student",
        headers=admin_hdr,
        json={
            "teacher_id": teacher_id,
            "student_id": stu1["student_id"],
            "subject_id": math_subj["id"],
            "academic_year": "2026-27",
        },
    )
    assert alloc_res.status_code == 201

    # Admin creates two MCQ questions in Mathematics
    q1_res = client.post(
        "/api/v1/admin/questions",
        headers=admin_hdr,
        json={
            "concept_id": math_con["id"],
            "question_type": "mcq",
            "difficulty": "easy",
            "prompt": "What is the HCF of 12 and 18?",
            "explanation": "GCD of 12 and 18 is 6.",
            "marks": 2.0,
            "options": [
                {"option_label": "A", "option_text": "6", "is_correct": True, "order_index": 1},
                {"option_label": "B", "option_text": "3", "is_correct": False, "order_index": 2},
            ],
        },
    )
    assert q1_res.status_code == 201, q1_res.text
    q1 = q1_res.json()

    q2_res = client.post(
        "/api/v1/admin/questions",
        headers=admin_hdr,
        json={
            "concept_id": math_con["id"],
            "question_type": "mcq",
            "difficulty": "medium",
            "prompt": "What is the LCM of 4 and 6?",
            "explanation": "Smallest common multiple is 12.",
            "marks": 2.0,
            "options": [
                {"option_label": "A", "option_text": "12", "is_correct": True, "order_index": 1},
                {"option_label": "B", "option_text": "24", "is_correct": False, "order_index": 2},
            ],
        },
    )
    assert q2_res.status_code == 201
    q2 = q2_res.json()

    # Teacher creates a weekly test with q1 and Student 1 completes it
    test_res = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": math_subj["id"],
            "chapter_id": math_ch["id"],
            "title": "Real Numbers Historical Test",
            "test_type": "weekly",
            "duration_minutes": 15,
            "status": "published",
            "questions": [{"question_id": q1["id"], "order_index": 1, "marks": 2.0}],
        },
    )
    assert test_res.status_code == 201, test_res.text
    test = test_res.json()

    start_res = client.post(f"/api/v1/student/tests/{test['id']}/start", headers=stu1_hdr)
    assert start_res.status_code == 200, start_res.text
    attempt_id = start_res.json()["attempt_id"]
    q1_opt_a = q1["options"][0]["id"]

    sub_res = client.post(
        f"/api/v1/student/tests/attempts/{attempt_id}/submit",
        headers=stu1_hdr,
        json={"answers": [{"question_id": q1["id"], "selected_option_id": q1_opt_a}]},
    )
    assert sub_res.status_code == 200, sub_res.text
    assert sub_res.json()["total_score"] == 2.0

    # --- Non-Admin RBAC checks on archive/restore ---
    for bad_hdr in (teacher_hdr, stu1_hdr, parent_hdr):
        assert client.post(f"/api/v1/admin/subjects/{math_subj['id']}/archive", headers=bad_hdr).status_code == 403
        assert client.post(f"/api/v1/admin/subjects/{math_subj['id']}/restore", headers=bad_hdr).status_code == 403
        assert client.post(f"/api/v1/admin/questions/{q1['id']}/archive", headers=bad_hdr).status_code == 403
        assert client.post(f"/api/v1/admin/questions/{q1['id']}/restore", headers=bad_hdr).status_code == 403

    # --- QUESTION ARCHIVE & RESTORE ---
    arch_q = client.post(f"/api/v1/admin/questions/{q1['id']}/archive", headers=admin_hdr)
    assert arch_q.status_code == 200
    assert arch_q.json()["is_active"] is False

    # Active listing excludes q1; archived_only returns q1; include_archived returns both
    q_active = client.get(f"/api/v1/admin/questions?chapter_id={math_ch['id']}", headers=admin_hdr).json()
    assert [q["id"] for q in q_active] == [q2["id"]]

    q_arch = client.get(f"/api/v1/admin/questions?chapter_id={math_ch['id']}&archived_only=true", headers=admin_hdr).json()
    assert [q["id"] for q in q_arch] == [q1["id"]]

    q_all = client.get(f"/api/v1/admin/questions?chapter_id={math_ch['id']}&include_archived=true", headers=admin_hdr).json()
    assert {q["id"] for q in q_all} == {q1["id"], q2["id"]}

    # Excluded from practice pool and new test creation
    practice_q = client.get(f"/api/v1/student/practice/concepts/{math_con['id']}", headers=stu1_hdr).json()
    assert [q["id"] for q in practice_q] == [q2["id"]]

    new_test_with_arch_q = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": math_subj["id"],
            "chapter_id": math_ch["id"],
            "title": "Should Reject Archived Q",
            "test_type": "weekly",
            "duration_minutes": 15,
            "status": "published",
            "questions": [{"question_id": q1["id"], "order_index": 1, "marks": 2.0}],
        },
    )
    assert new_test_with_arch_q.status_code == 400

    # Historical attempt & answers remain completely intact and readable
    stu_review = client.get(f"/api/v1/student/tests/attempts/{attempt_id}", headers=stu1_hdr)
    assert stu_review.status_code == 200
    assert stu_review.json()["answers"][0]["prompt"] == "What is the HCF of 12 and 18?"
    assert stu_review.json()["answers"][0]["marks_awarded"] == 2.0

    teacher_review = client.get(f"/api/v1/teacher/attempts/{attempt_id}", headers=teacher_hdr)
    assert teacher_review.status_code == 200
    assert teacher_review.json()["answers"][0]["prompt"] == "What is the HCF of 12 and 18?"

    with SessionLocal() as db:
        q1_db = db.get(Question, uuid.UUID(q1["id"]))
        assert q1_db is not None and q1_db.is_active is False
        ans_db = db.scalars(select(StudentAnswer).where(StudentAnswer.question_id == uuid.UUID(q1["id"]))).all()
        assert len(ans_db) == 1

    # Restore question and confirm it is selectable again
    rest_q = client.post(f"/api/v1/admin/questions/{q1['id']}/restore", headers=admin_hdr)
    assert rest_q.status_code == 200
    assert rest_q.json()["is_active"] is True
    practice_restored = client.get(f"/api/v1/student/practice/concepts/{math_con['id']}", headers=stu1_hdr).json()
    assert {q["id"] for q in practice_restored} == {q1["id"], q2["id"]}

    # --- SUBJECT ARCHIVE & RESTORE ---
    arch_subj = client.post(f"/api/v1/admin/subjects/{math_subj['id']}/archive", headers=admin_hdr)
    assert arch_subj.status_code == 200
    assert arch_subj.json()["is_active"] is False

    # Active listing excludes archived subject; include_archived returns it
    s_active = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
    assert [s["id"] for s in s_active] == [sci_subj["id"]]
    s_all = client.get(f"/api/v1/admin/subjects?class_id={cls_id}&include_archived=true", headers=admin_hdr).json()
    assert {s["id"] for s in s_all} == {math_subj["id"], sci_subj["id"]}

    # Excluded from new allocations and student/teacher active flows
    assert client.post(
        "/api/v1/admin/allocations/student-subject",
        headers=admin_hdr,
        json={"student_id": stu2["student_id"], "subject_id": math_subj["id"], "academic_year": "2026-27"},
    ).status_code == 400

    assert client.post(
        "/api/v1/admin/allocations/teacher-student",
        headers=admin_hdr,
        json={
            "teacher_id": teacher_id,
            "student_id": stu2["student_id"],
            "subject_id": math_subj["id"],
            "academic_year": "2026-27",
        },
    ).status_code == 400

    assert client.get("/api/v1/teacher/academic", headers=teacher_hdr).json()["subjects"] == []
    stu_bundle = client.get("/api/v1/student/academic", headers=stu1_hdr).json()
    assert [s["id"] for s in stu_bundle["subjects"]] == [sci_subj["id"]]
    assert client.get(f"/api/v1/student/chapters/{math_ch['id']}", headers=stu1_hdr).status_code == 404
    assert client.get(f"/api/v1/student/practice/concepts/{math_con['id']}", headers=stu1_hdr).status_code == 403
    assert client.get("/api/v1/student/tests", headers=stu1_hdr).json() == []

    # AI doubt session creation rejects archived subject without calling Gemini
    ai_arch = client.post(
        "/api/v1/student/ai-doubt/sessions",
        headers=stu1_hdr,
        json={"subject_id": math_subj["id"], "chapter_id": math_ch["id"], "concept_id": math_con["id"]},
    )
    assert ai_arch.status_code == 404

    # Historical subject attempts, analytics progress, and weekly reports remain accessible
    hist_attempt = client.get(f"/api/v1/student/tests/attempts/{attempt_id}", headers=stu1_hdr)
    assert hist_attempt.status_code == 200
    assert hist_attempt.json()["total_score"] == 2.0

    prog = client.get("/api/v1/student/analytics/progress", headers=stu1_hdr)
    assert prog.status_code == 200
    subj_names = {s["subject_name"] for s in prog.json()["subject_performance"]}
    assert "Mathematics" in subj_names and "Science" in subj_names

    rep_res = client.post(
        "/api/v1/admin/reports/generate-weekly",
        headers=admin_hdr,
    )
    assert rep_res.status_code == 200, rep_res.text
    stu1_report = next(r for r in rep_res.json() if r["student_id"] == stu1["student_id"])
    assert stu1_report["avg_test_score"] == 100.0
    assert any(c["subject"] == "Mathematics" for c in stu1_report["summary_json"]["chapters_covered"])

    with SessionLocal() as db:
        subj_db = db.get(Subject, uuid.UUID(math_subj["id"]))
        assert subj_db is not None and subj_db.is_active is False
        att_db = db.get(AttemptModel, uuid.UUID(attempt_id))
        assert att_db is not None

    # Restore subject and confirm student & teacher regain active access
    rest_subj = client.post(f"/api/v1/admin/subjects/{math_subj['id']}/restore", headers=admin_hdr)
    assert rest_subj.status_code == 200
    assert rest_subj.json()["is_active"] is True

    stu_bundle_after = client.get("/api/v1/student/academic", headers=stu1_hdr).json()
    assert {s["id"] for s in stu_bundle_after["subjects"]} == {math_subj["id"], sci_subj["id"]}
    assert client.get(f"/api/v1/student/chapters/{math_ch['id']}", headers=stu1_hdr).status_code == 200
    assert len(client.get("/api/v1/teacher/academic", headers=teacher_hdr).json()["subjects"]) == 1
