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
from app.models import User

TEST_JWT_SECRET = "test-phase21-super-secret-jwt-key-32-chars"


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


def test_question_paper_sets_admin_and_teacher_rbac_and_student_flow():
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

    admin_id = uuid.uuid4()
    with TestingSessionLocal() as db:
        db.add(User(id=admin_id, email="admin21@perc.edu", full_name="Admin 21", role="admin"))
        db.commit()

    admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
    with TestClient(app) as client:
        cls = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()
        cls_id = cls["id"]

        client.post(f"/api/v1/admin/syllabus/expand-cbse-10/{cls_id}", headers=admin_hdr)
        r_seed = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)
        assert r_seed.status_code == 200
        assert r_seed.json()["questions_created"] == 400

        subjs = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjs if s["code"] == "MATH-10")
        sci = next(s for s in subjs if s["code"] == "SCI-10")

        math_chs = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
        math_ch2 = next(c for c in math_chs if c["chapter_number"] == 2)

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "t21@perc.edu", "full_name": "Teacher 21"},
        ).json()
        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "s21@perc.edu",
                "full_name": "Student 21",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"], sci["id"]],
            },
        ).json()
        # Allocate Teacher ONLY to MATH-10 (not SCI-10)
        r_alloc = client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": teacher["teacher_id"],
                "student_id": student["student_id"],
                "subject_id": math["id"],
                "academic_year": "2026-2027",
            },
        )
        assert r_alloc.status_code in (200, 201)

        teacher_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"}
        student_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"}

        # 1. Admin Blueprint Auto-Assemble on MATH-10 Ch 2
        r_admin_auto = client.post(
            "/api/v1/admin/tests/auto-assemble",
            headers=admin_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Polynomials Blueprint Paper Set A",
                "test_type": "weekly",
                "duration_minutes": 30,
                "easy_count": 2,
                "medium_count": 2,
                "hard_count": 1,
                "status": "draft",
            },
        )
        assert r_admin_auto.status_code == 201
        admin_set = r_admin_auto.json()
        assert admin_set["question_count"] == 5
        assert admin_set["status"] == "draft"
        assert admin_set["teacher_name"] == "Teacher 21"
        diffs = [q["difficulty"] for q in admin_set["questions"]]
        assert diffs == ["easy", "easy", "medium", "medium", "hard"]

        # Publish Admin set
        r_pub = client.patch(
            f"/api/v1/admin/tests/{admin_set['id']}/status",
            headers=admin_hdr,
            json={"status": "published"},
        )
        assert r_pub.status_code == 200
        assert r_pub.json()["status"] == "published"

        # 2. Admin manual set + list + detail
        ch2_qs = client.get(f"/api/v1/admin/questions?chapter_id={math_ch2['id']}", headers=admin_hdr).json()
        assert len(ch2_qs) == 12  # 3 concepts x 4 progressive questions
        r_admin_manual = client.post(
            "/api/v1/admin/tests",
            headers=admin_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Polynomials Manual Set B",
                "test_type": "practice",
                "duration_minutes": 15,
                "status": "published",
                "questions": [
                    {"question_id": ch2_qs[0]["id"], "order_index": 1, "marks": 1},
                    {"question_id": ch2_qs[1]["id"], "order_index": 2, "marks": 1},
                ],
            },
        )
        assert r_admin_manual.status_code == 201
        r_admin_list = client.get(f"/api/v1/admin/tests?subject_id={math['id']}", headers=admin_hdr)
        assert r_admin_list.status_code == 200
        assert len(r_admin_list.json()) == 2

        # 3. Teacher Blueprint Auto-Assemble on assigned MATH-10 works; unassigned SCI-10 blocked (403)
        r_t_auto = client.post(
            "/api/v1/teacher/tests/auto-assemble",
            headers=teacher_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Teacher Polynomials Set",
                "test_type": "weekly",
                "duration_minutes": 25,
                "easy_count": 1,
                "medium_count": 2,
                "hard_count": 1,
                "status": "published",
            },
        )
        assert r_t_auto.status_code == 201
        t_set = r_t_auto.json()
        assert t_set["question_count"] == 4

        r_t_detail = client.get(f"/api/v1/teacher/tests/{t_set['id']}", headers=teacher_hdr)
        assert r_t_detail.status_code == 200
        assert r_t_detail.json()["questions"][0]["chapter_id"] == math_ch2["id"]

        r_t_unassigned = client.post(
            "/api/v1/teacher/tests/auto-assemble",
            headers=teacher_hdr,
            json={
                "subject_id": sci["id"],
                "title": "Unauthorized Science Set",
                "test_type": "weekly",
                "duration_minutes": 20,
                "easy_count": 1,
                "medium_count": 1,
                "hard_count": 0,
            },
        )
        assert r_t_unassigned.status_code == 403

        # Confirm AI question generator remains strictly Admin-only (403 for Teacher)
        r_t_ai = client.post(
            "/api/v1/admin/questions/ai-generate",
            headers=teacher_hdr,
            json={
                "concept_id": ch2_qs[0]["concept_id"],
                "question_type": "mcq",
                "difficulty": "easy",
                "count": 1,
            },
        )
        assert r_t_ai.status_code == 403

        # Confirm no /teacher/* AI endpoints exist in app routes
        teacher_ai_routes = [
            route.path for route in app.routes if "/teacher/" in getattr(route, "path", "") and "ai" in getattr(route, "path", "").lower()
        ]
        assert teacher_ai_routes == []

        # 4. Student can list published Question Paper Sets
        r_stu_tests = client.get("/api/v1/student/tests", headers=student_hdr)
        assert r_stu_tests.status_code == 200
        titles = {t["title"] for t in r_stu_tests.json()}
        assert "Polynomials Blueprint Paper Set A" in titles
        assert "Polynomials Manual Set B" in titles
        assert "Teacher Polynomials Set" in titles

    app.dependency_overrides.clear()
