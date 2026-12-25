from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient
import jwt
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import (
    Chapter,
    Concept,
    Question,
    QuestionOption,
    SchoolClass,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TestQuestion,
    User,
)

TEST_JWT_SECRET = "test-phase23b-runtime-stability-key-32"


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

    qc = {"n": 0}

    @event.listens_for(engine, "before_cursor_execute")
    def _count(conn, cursor, statement, parameters, context, executemany):
        qc["n"] += 1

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

    admin = User(id=uuid.uuid4(), email="a23b@test.local", full_name="Admin 23B", role="admin", is_active=True)
    teacher = User(id=uuid.uuid4(), email="t23b@test.local", full_name="Teacher 23B", role="teacher", is_active=True)
    student = User(id=uuid.uuid4(), email="s23b@test.local", full_name="Student 23B", role="student", is_active=True)
    other_student = User(id=uuid.uuid4(), email="o23b@test.local", full_name="Other Student", role="student", is_active=True)
    db.add_all([admin, teacher, student, other_student])
    db.flush()

    tp = TeacherProfile(user_id=teacher.id, employee_code="T-23B")
    sp = StudentProfile(user_id=student.id, class_id=cls.id, academic_year="2026-27")
    op = StudentProfile(user_id=other_student.id, class_id=cls.id, academic_year="2026-27")
    db.add_all([tp, sp, op])
    db.flush()

    subjects = []
    for code, name in [("MATH-10", "Mathematics"), ("SCI-10", "Science"), ("ENG-10", "English"), ("SOC-10", "Social")]:
        s = Subject(class_id=cls.id, name=name, code=code, is_active=True)
        db.add(s)
        db.flush()
        subjects.append(s)
        db.add(StudentSubjectMapping(student_id=sp.id, subject_id=s.id, academic_year="2026-27", is_active=True))
        db.add(TeacherStudentMapping(teacher_id=tp.id, student_id=sp.id, subject_id=s.id, academic_year="2026-27", is_active=True))

    ch1 = Chapter(subject_id=subjects[0].id, chapter_number=1, title="Real Numbers", glimpse="g", is_published=True, is_active=True)
    ch2 = Chapter(subject_id=subjects[0].id, chapter_number=2, title="Polynomials", glimpse="g", is_published=True, is_active=True)
    db.add_all([ch1, ch2])
    db.flush()

    con = Concept(
        chapter_id=ch1.id,
        order_index=1,
        title="FTA",
        simple_explanation="Simple",
        detailed_explanation="Detailed",
        syllabus_status="active",
        is_active=True,
    )
    db.add(con)
    db.flush()

    created_qs = []
    for i in range(1, 21):
        q = Question(
            concept_id=con.id,
            question_type="mcq",
            difficulty="easy" if i <= 10 else "medium",
            prompt=f"Q{i}: Prime factor test?",
            correct_answer={"option": "A"},
            explanation=f"Explanation {i}",
            marks=1.0,
            is_active=True,
        )
        db.add(q)
        db.flush()
        for lbl, ok, idx in [("A", True, 1), ("B", False, 2), ("C", False, 3), ("D", False, 4)]:
            db.add(QuestionOption(question_id=q.id, option_label=lbl, option_text=f"Opt {lbl}", is_correct=ok, order_index=idx))
        created_qs.append(q)

    test = Test(
        subject_id=subjects[0].id,
        chapter_id=ch1.id,
        teacher_id=tp.id,
        title="Ch1 Mastery Assessment",
        test_type="chapter_mastery",
        is_chapter_mastery=True,
        passing_threshold_pct=80.0,
        duration_minutes=20,
        total_marks=10.0,
        status="published",
    )
    db.add(test)
    db.flush()
    for idx, q in enumerate(created_qs[:10], start=1):
        db.add(TestQuestion(test_id=test.id, question_id=q.id, order_index=idx, marks=1.0, question_role="current_chapter"))
    db.commit()

    meta = {
        "admin": admin.id,
        "teacher": teacher.id,
        "student": student.id,
        "other_student": other_student.id,
        "test_id": str(test.id),
    }
    db.close()
    return TestClient(app), qc, meta


def test_phase23b_submit_flow_duplicate_409_and_query_bounds():
    client, qc, meta = _setup_env()
    try:
        hdr_a = {"Authorization": f"Bearer {_token(meta['admin'])}"}
        hdr_t = {"Authorization": f"Bearer {_token(meta['teacher'])}"}
        hdr_s = {"Authorization": f"Bearer {_token(meta['student'])}"}
        hdr_o = {"Authorization": f"Bearer {_token(meta['other_student'])}"}

        # 1. Admin overview uses constant GROUP BY queries regardless of subject count (4 subjects)
        qc["n"] = 0
        res = client.get("/api/v1/admin/overview", headers=hdr_a)
        assert res.status_code == 200
        assert res.json()["active_subjects_count"] == 4
        assert qc["n"] <= 12, f"Expected batched admin overview queries, got {qc['n']}"

        # 2. Teacher questions (20 qs) must NOT exhibit N+1 (old code did ~44 queries)
        qc["n"] = 0
        res = client.get("/api/v1/teacher/questions", headers=hdr_t)
        assert res.status_code == 200
        assert len(res.json()) == 20
        assert qc["n"] <= 8, f"Expected batched teacher questions queries, got {qc['n']}"

        # 3. Admin questions (20 qs) must NOT exhibit N+1 (old code did ~42 queries)
        qc["n"] = 0
        res = client.get("/api/v1/admin/questions", headers=hdr_a)
        assert res.status_code == 200
        assert len(res.json()) == 20
        assert qc["n"] <= 6, f"Expected batched admin questions queries, got {qc['n']}"

        # 4. Start test & verify batched exposure tracking (no per-question N+1)
        qc["n"] = 0
        start_res = client.post(f"/api/v1/student/tests/{meta['test_id']}/start", headers=hdr_s)
        assert start_res.status_code == 200
        start_queries = qc["n"]
        assert start_queries <= 40, f"Start test still too query-heavy: {start_queries}"
        attempt = start_res.json()
        attempt_id = attempt["attempt_id"]
        assert len(attempt["questions"]) == 10

        # Build 9/10 correct answers (90% -> passes 80% threshold & unlocks Ch2)
        answers = []
        for idx, q in enumerate(attempt["questions"]):
            opt_idx = 0 if idx < 9 else 1
            answers.append(
                {
                    "question_id": q["id"],
                    "selected_option_id": q["options"][opt_idx]["id"],
                    "answer_text": None,
                    "time_taken_seconds": 5,
                }
            )

        # 5. Another student cannot submit this attempt
        forbid = client.post(
            f"/api/v1/student/tests/attempts/{attempt_id}/submit",
            headers=hdr_o,
            json={"answers": answers},
        )
        assert forbid.status_code == 403

        # 6. Manual submit succeeds, returns full review, unlocks next chapter
        qc["n"] = 0
        sub_res = client.post(
            f"/api/v1/student/tests/attempts/{attempt_id}/submit",
            headers=hdr_s,
            json={"answers": answers},
        )
        assert sub_res.status_code == 200
        submit_queries = qc["n"]
        review = sub_res.json()
        assert review["status"] == "evaluated"
        assert review["total_score"] == 9.0
        assert review["max_score"] == 10.0
        assert review["chapter_mastery_pct"] == 90.0
        assert review["chapter_passed"] is True
        assert review["next_chapter_unlocked"] is True
        assert len(review["answers"]) == 10
        assert submit_queries <= 70, f"Submit still too query-heavy: {submit_queries}"

        # 7. Duplicate submit returns HTTP 409 (prevents duplicate attempts/scoring)
        dup_res = client.post(
            f"/api/v1/student/tests/attempts/{attempt_id}/submit",
            headers=hdr_s,
            json={"answers": answers},
        )
        assert dup_res.status_code == 409

        # 8. Attempt review GET uses batched option lookup (no N+1)
        qc["n"] = 0
        rev_res = client.get(f"/api/v1/student/tests/attempts/{attempt_id}", headers=hdr_s)
        assert rev_res.status_code == 200
        assert rev_res.json()["total_score"] == 9.0
        assert qc["n"] <= 12, f"Expected batched review queries, got {qc['n']}"
    finally:
        app.dependency_overrides.clear()
