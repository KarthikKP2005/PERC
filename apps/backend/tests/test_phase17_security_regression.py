import base64
from datetime import datetime, timedelta, timezone
import json
from unittest.mock import patch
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
    AcademicCalendar,
    Chapter,
    Concept,
    ParentProfile,
    Question,
    SchoolClass,
    StudentChapterMastery,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    TestAttempt as AttemptModel,
    User,
)
from app.services.chapter_mastery_service import (
    _get_or_create_exposure,
    ensure_student_subject_progression,
)

TEST_JWT_SECRET = "test-phase17-super-secret-jwt-key-32-chars"


def _token(user_id: uuid.UUID) -> str:
    return jwt.encode(
        {
            "sub": str(user_id),
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_phase17_security_and_concurrency_hardening():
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
            supabase_url="",
            supabase_jwt_secret=TEST_JWT_SECRET,
            supabase_jwt_audience="authenticated",
            supabase_allow_hs256=True,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    # Seed multi-subject, multi-class, cross-teacher isolation fixture
    ids = {
        "admin": uuid.uuid4(),
        "t_math": uuid.uuid4(),
        "t_sci": uuid.uuid4(),
        "student": uuid.uuid4(),
        "parent": uuid.uuid4(),
        "c10": uuid.uuid4(),
        "c9": uuid.uuid4(),
        "math": uuid.uuid4(),
        "sci": uuid.uuid4(),
        "math_ch1": uuid.uuid4(),
        "sci_ch1": uuid.uuid4(),
        "math_con": uuid.uuid4(),
        "sci_con": uuid.uuid4(),
        "q_subj": uuid.uuid4(),
        "inprog_attempt": uuid.uuid4(),
        "pending_attempt": uuid.uuid4(),
    }

    with TestingSessionLocal() as db:
        db.add_all(
            [
                User(id=ids["admin"], email="admin17@perc.edu", full_name="Admin 17", role="admin"),
                User(id=ids["t_math"], email="tmath17@perc.edu", full_name="Math Teacher", role="teacher"),
                User(id=ids["t_sci"], email="tsci17@perc.edu", full_name="Sci Teacher", role="teacher"),
                User(id=ids["student"], email="stu17@perc.edu", full_name="Student 17", role="student"),
                User(id=ids["parent"], email="par17@perc.edu", full_name="Parent 17", role="parent"),
            ]
        )
        db.add_all(
            [
                SchoolClass(id=ids["c10"], name="Class 10", board="CBSE", academic_year="2026-2027"),
                SchoolClass(id=ids["c9"], name="Class 9", board="CBSE", academic_year="2026-2027"),
            ]
        )
        db.flush()

        tp_math = TeacherProfile(user_id=ids["t_math"], employee_code="TM17", subject_expertise=["Math"])
        tp_sci = TeacherProfile(user_id=ids["t_sci"], employee_code="TS17", subject_expertise=["Science"])
        sp = StudentProfile(user_id=ids["student"], class_id=ids["c10"], academic_year="2026-2027")
        pp = ParentProfile(user_id=ids["parent"], occupation="Parent")
        db.add_all([tp_math, tp_sci, sp, pp])
        db.flush()

        db.add_all(
            [
                Subject(id=ids["math"], class_id=ids["c10"], name="Math", code="MATH-10", is_active=True),
                Subject(id=ids["sci"], class_id=ids["c10"], name="Science", code="SCI-10", is_active=True),
            ]
        )
        db.flush()

        db.add_all(
            [
                Chapter(
                    id=ids["math_ch1"],
                    subject_id=ids["math"],
                    chapter_number=1,
                    title="Real Numbers",
                    is_published=True,
                    is_active=True,
                ),
                Chapter(
                    id=ids["sci_ch1"],
                    subject_id=ids["sci"],
                    chapter_number=1,
                    title="Chemical Reactions",
                    is_published=True,
                    is_active=True,
                ),
            ]
        )
        db.flush()

        db.add_all(
            [
                Concept(
                    id=ids["math_con"],
                    chapter_id=ids["math_ch1"],
                    order_index=1,
                    title="HCF & LCM",
                    is_active=True,
                ),
                Concept(
                    id=ids["sci_con"],
                    chapter_id=ids["sci_ch1"],
                    order_index=1,
                    title="Balancing Equations",
                    is_active=True,
                ),
            ]
        )
        db.flush()

        q_subj = Question(
            id=ids["q_subj"],
            concept_id=ids["sci_con"],
            question_type="subjective",
            difficulty="medium",
            prompt="Explain redox reaction.",
            correct_answer={"keywords": ["oxidation", "reduction"]},
            marks=4,
            is_active=True,
        )
        db.add(q_subj)

        db.add_all(
            [
                StudentSubjectMapping(student_id=sp.id, subject_id=ids["math"], academic_year="2026-2027", is_active=True),
                StudentSubjectMapping(student_id=sp.id, subject_id=ids["sci"], academic_year="2026-2027", is_active=True),
                # Math teacher is ONLY assigned Math; Sci teacher ONLY Science
                TeacherStudentMapping(
                    teacher_id=tp_math.id, student_id=sp.id, subject_id=ids["math"], academic_year="2026-2027", is_active=True
                ),
                TeacherStudentMapping(
                    teacher_id=tp_sci.id, student_id=sp.id, subject_id=ids["sci"], academic_year="2026-2027", is_active=True
                ),
                StudentParentMapping(student_id=sp.id, parent_id=pp.id, relationship_type="mother"),
            ]
        )
        db.flush()

        db.add_all(
            [
                AttemptModel(
                    id=ids["inprog_attempt"],
                    student_id=sp.id,
                    chapter_id=ids["sci_ch1"],
                    attempt_mode="chapter_mastery",
                    status="in_progress",
                    max_score=4,
                ),
                AttemptModel(
                    id=ids["pending_attempt"],
                    student_id=sp.id,
                    chapter_id=ids["sci_ch1"],
                    attempt_mode="chapter_mastery",
                    status="pending_review",
                    max_score=4,
                ),
                AcademicCalendar(
                    class_id=ids["c10"],
                    subject_id=ids["math"],
                    title="Class 10 Math Midterm",
                    event_type="exam",
                    event_date=(datetime.now(timezone.utc) + timedelta(days=5)).date(),
                ),
                AcademicCalendar(
                    class_id=ids["c9"],
                    subject_id=None,
                    title="Class 9 Secret Exam",
                    event_type="exam",
                    event_date=(datetime.now(timezone.utc) + timedelta(days=6)).date(),
                ),
            ]
        )
        db.flush()

        # Verify progression & exposure creation are idempotent across repeat calls
        rows1 = ensure_student_subject_progression(db, sp.id, ids["math"])
        rows2 = ensure_student_subject_progression(db, sp.id, ids["math"])
        assert len(rows1) == 1 and rows1[0].id == rows2[0].id
        exp1 = _get_or_create_exposure(db, sp.id, ids["q_subj"], ids["sci_ch1"], ids["sci_con"])
        exp2 = _get_or_create_exposure(db, sp.id, ids["q_subj"], ids["sci_ch1"], ids["sci_con"])
        assert exp1.id == exp2.id
        db.commit()

        # 1. Verify JWKS PyJWKClientError returns 401/503 instead of HTTP 500
        def _b64u(obj: dict) -> str:
            raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

        es256_fake = (
            f"{_b64u({'alg': 'ES256', 'kid': 'bad-kid', 'typ': 'JWT'})}"
            f".{_b64u({'sub': str(ids['student'])})}.fake_sig"
        )
        jwks_settings = Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite://",
            supabase_url="https://example.supabase.co",
            supabase_allow_hs256=False,
        )
        app.dependency_overrides[get_settings] = lambda: jwks_settings
        with patch("app.core.security._get_jwks_client") as mock_jwks:
            mock_jwks.return_value.get_signing_key_from_jwt.side_effect = jwt.PyJWKClientError("kid missing")
            with TestClient(app) as client:
                r_jwks = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {es256_fake}"})
                assert r_jwks.status_code == 401
            mock_jwks.return_value.get_signing_key_from_jwt.side_effect = jwt.PyJWKClientConnectionError("timeout")
            with TestClient(app) as client:
                r_conn = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {es256_fake}"})
                assert r_conn.status_code == 503
        app.dependency_overrides[get_settings] = override_settings

        t_math_hdr = {"Authorization": f"Bearer {_token(ids['t_math'])}"}
        t_sci_hdr = {"Authorization": f"Bearer {_token(ids['t_sci'])}"}
        stu_hdr = {"Authorization": f"Bearer {_token(ids['student'])}"}
        par_hdr = {"Authorization": f"Bearer {_token(ids['parent'])}"}

        with TestClient(app) as client:
            # 2. Cross-subject subjective grading IDOR blocked + in_progress grading blocked
            sample_grade = [
                {
                    "question_id": str(ids["q_subj"]),
                    "marks_awarded": 2.0,
                    "is_correct": True,
                    "feedback_note": "Good",
                }
            ]
            r_inprog = client.post(
                f"/api/v1/teacher/attempts/{ids['inprog_attempt']}/evaluate",
                headers=t_sci_hdr,
                json={"grades": sample_grade},
            )
            assert r_inprog.status_code == 400

            r_cross_grade = client.post(
                f"/api/v1/teacher/attempts/{ids['pending_attempt']}/evaluate",
                headers=t_math_hdr,
                json={"grades": sample_grade},
            )
            assert r_cross_grade.status_code == 403

            # 3. Cross-subject teacher doubt read/answer blocked
            r_doubt = client.post(
                "/api/v1/student/doubts",
                headers=stu_hdr,
                json={"concept_id": str(ids["sci_con"]), "doubt_text": "What is oxidation here?"},
            )
            assert r_doubt.status_code == 201
            sci_doubt_id = r_doubt.json()["id"]

            r_math_doubts = client.get("/api/v1/teacher/doubts", headers=t_math_hdr)
            assert r_math_doubts.status_code == 200
            assert all(d["id"] != sci_doubt_id for d in r_math_doubts.json())

            r_math_read = client.get(f"/api/v1/teacher/doubts/{sci_doubt_id}", headers=t_math_hdr)
            assert r_math_read.status_code == 403

            r_math_ans = client.post(
                f"/api/v1/teacher/doubts/{sci_doubt_id}/answer",
                headers=t_math_hdr,
                json={"answer_text": "Unauthorized reply", "mark_resolved": False},
            )
            assert r_math_ans.status_code == 403

            # 4. Parent overview does NOT leak exams from unrelated Class 9
            r_par = client.get("/api/v1/parent/overview", headers=par_hdr)
            assert r_par.status_code == 200
            exam_titles = [e["title"] for e in r_par.json()["upcoming_examinations"]]
            assert "Class 10 Math Midterm" in exam_titles
            assert "Class 9 Secret Exam" not in exam_titles

    app.dependency_overrides.clear()
