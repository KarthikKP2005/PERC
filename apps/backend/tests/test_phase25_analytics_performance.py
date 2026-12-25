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
    ConceptTeachingProgress,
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

TEST_JWT_SECRET = "test-phase25-analytics-perf-jwt-key-32"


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


def _setup(concepts_per_chapter: int):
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

    teacher_u = User(id=uuid.uuid4(), email="t25@test.local", full_name="Teacher 25", role="teacher", is_active=True)
    student_u = User(id=uuid.uuid4(), email="s25@test.local", full_name="Student 25", role="student", is_active=True)
    other_u = User(id=uuid.uuid4(), email="o25@test.local", full_name="Other 25", role="student", is_active=True)
    db.add_all([teacher_u, student_u, other_u])
    db.flush()

    tp = TeacherProfile(user_id=teacher_u.id, employee_code="T-25")
    sp = StudentProfile(user_id=student_u.id, class_id=cls.id, academic_year="2026-27")
    op = StudentProfile(user_id=other_u.id, class_id=cls.id, academic_year="2026-27")
    db.add_all([tp, sp, op])
    db.flush()

    subjects = []
    for code, name in [("MATH-10", "Mathematics"), ("SCI-10", "Science")]:
        s = Subject(class_id=cls.id, name=name, code=code, is_active=True)
        db.add(s)
        db.flush()
        subjects.append(s)
        db.add(StudentSubjectMapping(student_id=sp.id, subject_id=s.id, academic_year="2026-27", is_active=True))
        db.add(TeacherStudentMapping(teacher_id=tp.id, student_id=sp.id, subject_id=s.id, academic_year="2026-27", is_active=True))

    ch1 = Chapter(subject_id=subjects[0].id, chapter_number=1, title="Ch 1", glimpse="g", is_published=True, is_active=True)
    ch2 = Chapter(subject_id=subjects[0].id, chapter_number=2, title="Ch 2", glimpse="g", is_published=True, is_active=True)
    db.add_all([ch1, ch2])
    db.flush()

    qs_for_test = []
    for ch in (ch1, ch2):
        for i in range(1, concepts_per_chapter + 1):
            con = Concept(
                chapter_id=ch.id,
                order_index=i,
                title=f"C {ch.chapter_number}.{i}",
                simple_explanation="S",
                detailed_explanation="D",
                syllabus_status="active",
                is_active=True,
            )
            db.add(con)
            db.flush()
            if i == 1 and ch.id == ch1.id:
                db.add(ConceptTeachingProgress(concept_id=con.id, class_id=cls.id, teacher_id=tp.id, is_completed=True))
            q = Question(
                concept_id=con.id,
                question_type="mcq",
                difficulty="easy",
                prompt=f"Q {ch.chapter_number}.{i}",
                correct_answer={"option": "A"},
                explanation="E",
                marks=1.0,
                is_active=True,
            )
            db.add(q)
            db.flush()
            for lbl, ok, ord_i in [("A", True, 1), ("B", False, 2)]:
                db.add(QuestionOption(question_id=q.id, option_label=lbl, option_text=lbl, is_correct=ok, order_index=ord_i))
            if ch.id == ch1.id and len(qs_for_test) < 4:
                qs_for_test.append(q)

    test = Test(
        subject_id=subjects[0].id,
        chapter_id=ch1.id,
        teacher_id=tp.id,
        title="Ch1 Test",
        test_type="chapter_mastery",
        is_chapter_mastery=True,
        passing_threshold_pct=80.0,
        duration_minutes=15,
        total_marks=float(len(qs_for_test)),
        status="published",
    )
    db.add(test)
    db.flush()
    for idx, q in enumerate(qs_for_test, start=1):
        db.add(TestQuestion(test_id=test.id, question_id=q.id, order_index=idx, marks=1.0, question_role="current_chapter"))
    db.commit()

    meta = {"student": student_u.id, "other": other_u.id, "test_id": str(test.id)}
    db.close()
    return TestClient(app), qc, meta


def test_phase25_analytics_and_academic_constant_query_bounds():
    counts_by_scale = {}
    for scale in (4, 16):
        client, qc, meta = _setup(concepts_per_chapter=scale)
        try:
            hdr_s = {"Authorization": f"Bearer {_token(meta['student'])}"}
            hdr_o = {"Authorization": f"Bearer {_token(meta['other'])}"}

            # Submit an attempt with mixed accuracy
            start = client.post(f"/api/v1/student/tests/{meta['test_id']}/start", headers=hdr_s).json()
            ans = [
                {
                    "question_id": q["id"],
                    "selected_option_id": q["options"][0 if idx < 2 else 1]["id"],
                    "answer_text": None,
                    "time_taken_seconds": 3,
                }
                for idx, q in enumerate(start["questions"])
            ]
            sub = client.post(
                f"/api/v1/student/tests/attempts/{start['attempt_id']}/submit",
                headers=hdr_s,
                json={"answers": ans},
            )
            assert sub.status_code == 200

            qc["n"] = 0
            r_acad = client.get("/api/v1/student/academic", headers=hdr_s)
            assert r_acad.status_code == 200
            acad_q = qc["n"]
            acad_body = r_acad.json()
            assert len(acad_body["chapters"]) == 2
            assert acad_body["chapters"][0]["is_unlocked"] is True
            assert acad_body["chapters"][1]["is_unlocked"] is True

            qc["n"] = 0
            r_prog = client.get("/api/v1/student/analytics/progress", headers=hdr_s)
            assert r_prog.status_code == 200
            prog_q = qc["n"]
            prog_body = r_prog.json()
            assert prog_body["total_questions_attempted"] == 4
            assert prog_body["overall_accuracy_pct"] == 50.0
            assert len(prog_body["concept_mastery"]) == scale * 2

            qc["n"] = 0
            r_weak = client.get("/api/v1/student/analytics/weak-concepts", headers=hdr_s)
            assert r_weak.status_code == 200
            weak_q = qc["n"]
            assert "weak_concepts" in r_weak.json()

            # Cross-student isolation: unenrolled student sees 0 chapters/attempts
            r_other = client.get("/api/v1/student/analytics/progress", headers=hdr_o)
            assert r_other.status_code == 200
            assert r_other.json()["total_questions_attempted"] == 0

            assert acad_q <= 10, f"GET /student/academic too many queries: {acad_q}"
            assert prog_q <= 18, f"GET /student/analytics/progress too many queries: {prog_q}"
            assert weak_q <= 35, f"GET /student/analytics/weak-concepts too many queries: {weak_q}"

            counts_by_scale[scale] = (acad_q, prog_q, weak_q)
        finally:
            app.dependency_overrides.clear()

    # Query counts MUST be identical (O(1)) when concept count quadruples (8 -> 32 concepts)
    assert counts_by_scale[4] == counts_by_scale[16], f"Query count grew with concepts: {counts_by_scale}"
