from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import (
    Chapter,
    Concept,
    ParentProfile,
    Question,
    SchoolClass,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    User,
)

TEST_JWT_SECRET = "test-phase26-functional-gaps-key-32"


def _token(uid: uuid.UUID) -> str:
    return jwt.encode(
        {
            "sub": str(uid),
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def _setup_env():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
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
            supabase_allow_hs256=True,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    db = TestingSessionLocal()
    cls = SchoolClass(name="Class 10", board="CBSE", academic_year="2026-27")
    db.add(cls)
    db.flush()

    admin_u = User(id=uuid.uuid4(), email="a26@test.local", full_name="Admin 26", role="admin", is_active=True)
    teacher_u = User(id=uuid.uuid4(), email="t26@test.local", full_name="Assigned Teacher", role="teacher", is_active=True)
    other_teacher_u = User(id=uuid.uuid4(), email="ot26@test.local", full_name="Unassigned Teacher", role="teacher", is_active=True)
    stu1_u = User(id=uuid.uuid4(), email="s1_26@test.local", full_name="Child One", role="student", is_active=True)
    stu2_u = User(id=uuid.uuid4(), email="s2_26@test.local", full_name="Child Two", role="student", is_active=True)
    other_stu_u = User(id=uuid.uuid4(), email="os26@test.local", full_name="Unrelated Student", role="student", is_active=True)
    parent_u = User(id=uuid.uuid4(), email="p26@test.local", full_name="Parent 26", role="parent", is_active=True)
    db.add_all([admin_u, teacher_u, other_teacher_u, stu1_u, stu2_u, other_stu_u, parent_u])
    db.flush()

    tp1 = TeacherProfile(user_id=teacher_u.id, employee_code="T-26A")
    tp2 = TeacherProfile(user_id=other_teacher_u.id, employee_code="T-26B")
    sp1 = StudentProfile(user_id=stu1_u.id, class_id=cls.id, academic_year="2026-27")
    sp2 = StudentProfile(user_id=stu2_u.id, class_id=cls.id, academic_year="2026-27")
    sp3 = StudentProfile(user_id=other_stu_u.id, class_id=cls.id, academic_year="2026-27")
    pp = ParentProfile(user_id=parent_u.id)
    db.add_all([tp1, tp2, sp1, sp2, sp3, pp])
    db.flush()

    db.add(StudentParentMapping(student_id=sp1.id, parent_id=pp.id))
    db.add(StudentParentMapping(student_id=sp2.id, parent_id=pp.id))

    math = Subject(class_id=cls.id, name="Mathematics", code="MATH-10", is_active=True)
    db.add(math)
    db.flush()

    for sp in (sp1, sp2, sp3):
        db.add(StudentSubjectMapping(student_id=sp.id, subject_id=math.id, academic_year="2026-27", is_active=True))
    db.add(TeacherStudentMapping(teacher_id=tp1.id, student_id=sp1.id, subject_id=math.id, academic_year="2026-27", is_active=True))
    db.add(TeacherStudentMapping(teacher_id=tp1.id, student_id=sp2.id, subject_id=math.id, academic_year="2026-27", is_active=True))

    ch1 = Chapter(subject_id=math.id, chapter_number=1, title="Real Numbers", glimpse="g", is_published=True, is_active=True)
    ch2 = Chapter(subject_id=math.id, chapter_number=2, title="Polynomials", glimpse="g", is_published=True, is_active=True)
    db.add_all([ch1, ch2])
    db.flush()

    con = Concept(
        chapter_id=ch1.id,
        order_index=1,
        title="Irrationality",
        simple_explanation="S",
        detailed_explanation="D",
        syllabus_status="active",
        is_active=True,
    )
    db.add(con)
    db.flush()

    subj_q = Question(
        concept_id=con.id,
        question_type="subjective",
        difficulty="medium",
        prompt="Prove that sqrt(2) is irrational.",
        correct_answer={"rubric": "Assumption 1m, contradiction 2m, conclusion 1m", "reference_answer": "Proof by contradiction"},
        explanation="Proof by contradiction.",
        marks=4.0,
        is_active=True,
    )
    db.add(subj_q)
    db.commit()

    meta = {
        "admin": admin_u.id,
        "teacher": teacher_u.id,
        "other_teacher": other_teacher_u.id,
        "stu1": stu1_u.id,
        "stu1_profile": str(sp1.id),
        "stu2_profile": str(sp2.id),
        "other_stu_profile": str(sp3.id),
        "parent": parent_u.id,
        "math_id": str(math.id),
        "ch1_id": str(ch1.id),
        "con_id": str(con.id),
        "tp1_id": str(tp1.id),
    }
    db.close()
    return TestClient(app), meta


def test_phase26_grading_queue_parent_multichild_and_admin_subjective():
    client, meta = _setup_env()
    try:
        hdr_a = {"Authorization": f"Bearer {_token(meta['admin'])}"}
        hdr_t = {"Authorization": f"Bearer {_token(meta['teacher'])}"}
        hdr_ot = {"Authorization": f"Bearer {_token(meta['other_teacher'])}"}
        hdr_s1 = {"Authorization": f"Bearer {_token(meta['stu1'])}"}
        hdr_p = {"Authorization": f"Bearer {_token(meta['parent'])}"}

        # Task C: Admin creates a subjective question with rubric + reference answer and builds a test
        q_res = client.post(
            "/api/v1/admin/questions",
            headers=hdr_a,
            json={
                "concept_id": meta["con_id"],
                "question_type": "subjective",
                "difficulty": "hard",
                "prompt": "Prove that sqrt(3) is irrational with full steps.",
                "correct_answer": {
                    "rubric": "Assume rational 1m, derive contradiction 2m, conclude 1m.",
                    "reference_answer": "Assume sqrt(3) = a/b in lowest terms...",
                },
                "explanation": "Use proof by contradiction.",
                "marks": 4.0,
                "options": [],
            },
        )
        assert q_res.status_code == 201
        created_q = q_res.json()
        assert created_q["question_type"] == "subjective"
        assert created_q["marks"] == 4.0

        test_res = client.post(
            "/api/v1/admin/tests",
            headers=hdr_a,
            json={
                "subject_id": meta["math_id"],
                "chapter_id": meta["ch1_id"],
                "title": "Ch1 Subjective Set",
                "test_type": "weekly",
                "duration_minutes": 20,
                "teacher_id": meta["tp1_id"],
                "status": "published",
                "questions": [{"question_id": created_q["id"], "order_index": 1, "marks": 4.0}],
            },
        )
        assert test_res.status_code == 201
        # Teacher sees the assigned test
        t_tests = client.get("/api/v1/teacher/tests", headers=hdr_t)
        assert t_tests.status_code == 200
        assert any(t["id"] == test_res.json()["id"] for t in t_tests.json())

        # Task A: Student starts dynamic chapter mastery assessment (test_id=None) with subjective Q
        start_res = client.post(f"/api/v1/student/chapters/{meta['ch1_id']}/assessment/start", headers=hdr_s1)
        assert start_res.status_code == 200
        att_data = start_res.json()
        attempt_id = att_data["attempt_id"]
        sub_q_id = att_data["questions"][0]["id"]

        sub_res = client.post(
            f"/api/v1/student/tests/attempts/{attempt_id}/submit",
            headers=hdr_s1,
            json={
                "answers": [
                    {
                        "question_id": sub_q_id,
                        "selected_option_id": None,
                        "answer_text": "Suppose sqrt(2)=a/b coprime, contradiction follows.",
                        "time_taken_seconds": 120,
                    }
                ]
            },
        )
        assert sub_res.status_code == 200
        assert sub_res.json()["status"] == "pending_review"
        assert sub_res.json()["next_chapter_unlocked"] is False

        # Assigned teacher sees dynamic test_id=None attempt in pending-grading queue
        q_assigned = client.get("/api/v1/teacher/attempts/pending-grading", headers=hdr_t)
        assert q_assigned.status_code == 200
        pending_ids = [x["attempt_id"] for x in q_assigned.json()]
        assert attempt_id in pending_ids

        # Unassigned teacher sees NOTHING and gets 403 on evaluate
        q_other = client.get("/api/v1/teacher/attempts/pending-grading", headers=hdr_ot)
        assert q_other.status_code == 200
        assert q_other.json() == []
        eval_forbid = client.post(
            f"/api/v1/teacher/attempts/{attempt_id}/evaluate",
            headers=hdr_ot,
            json={"grades": [{"question_id": sub_q_id, "marks_awarded": 4.0, "is_correct": True}]},
        )
        assert eval_forbid.status_code == 403

        # Assigned teacher grades ALL subjective questions -> >=80% unlocks Ch2 and clears queue
        eval_ok = client.post(
            f"/api/v1/teacher/attempts/{attempt_id}/evaluate",
            headers=hdr_t,
            json={
                "grades": [
                    {
                        "question_id": q["id"],
                        "marks_awarded": q["marks"],
                        "is_correct": True,
                        "feedback_note": "Clear contradiction proof.",
                    }
                    for q in att_data["questions"]
                ]
            },
        )
        assert eval_ok.status_code == 200
        assert eval_ok.json()["status"] == "evaluated"
        assert eval_ok.json()["next_chapter_unlocked"] is True

        q_after = client.get("/api/v1/teacher/attempts/pending-grading", headers=hdr_t)
        assert attempt_id not in [x["attempt_id"] for x in q_after.json()]

        # Task B: Parent with multiple children sees both & cannot access unrelated 3rd student
        p_ov = client.get("/api/v1/parent/overview", headers=hdr_p)
        assert p_ov.status_code == 200
        child_ids = {c["student_id"] for c in p_ov.json()["children"]}
        assert child_ids == {meta["stu1_profile"], meta["stu2_profile"]}

        p_c1 = client.get(f"/api/v1/parent/children/{meta['stu1_profile']}/progress", headers=hdr_p)
        p_c2 = client.get(f"/api/v1/parent/children/{meta['stu2_profile']}/progress", headers=hdr_p)
        p_c3 = client.get(f"/api/v1/parent/children/{meta['other_stu_profile']}/progress", headers=hdr_p)
        assert p_c1.status_code == 200
        assert p_c2.status_code == 200
        assert p_c3.status_code == 403
        assert p_c1.json()["student_name"] == "Child One"
        assert p_c2.json()["student_name"] == "Child Two"
    finally:
        app.dependency_overrides.clear()
