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
from app.models import ConceptPerformance, User

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID, aud: str = "authenticated") -> str:
    payload = {
        "sub": str(user_id),
        "aud": aud,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def env():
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
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    admin_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(User(id=admin_id, email="admin@perc.edu", full_name="System Admin", role="admin"))
        db.commit()

    with TestClient(app) as client:
        yield client, admin_id, SessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_jwt_audience_validation(env):
    client, admin_id, _ = env
    bad_aud = {"Authorization": f"Bearer {_token(admin_id, aud='wrong-aud')}"}
    assert client.get("/api/v1/auth/me", headers=bad_aud).status_code == 401


def test_day2_full_academic_workflow_and_rbac(env):
    client, admin_id, SessionLocal = env
    admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}

    # 1. Create Class & Academic Year
    cls_res = client.post(
        "/api/v1/admin/classes",
        headers=admin_hdr,
        json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
    )
    assert cls_res.status_code == 201
    class_id = cls_res.json()["id"]

    # 2. Initialize CBSE Class 10 Maths & Science Syllabus (idempotent)
    init_res = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{class_id}", headers=admin_hdr)
    assert init_res.status_code == 200
    assert init_res.json()["subjects_created"] == 2
    assert init_res.json()["chapters_created"] == 2
    assert init_res.json()["concepts_created"] == 8

    init_again = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{class_id}", headers=admin_hdr)
    assert init_again.status_code == 200
    assert init_again.json()["subjects_created"] == 0

    subjects = client.get(f"/api/v1/admin/subjects?class_id={class_id}", headers=admin_hdr).json()
    math = next(s for s in subjects if s["code"] == "MATH-10")
    science = next(s for s in subjects if s["code"] == "SCI-10")

    math_chapters = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
    math_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={math_chapters[0]['id']}", headers=admin_hdr).json()
    euclid = next(c for c in math_concepts if "Euclid" in c["title"])
    assert euclid["syllabus_status"] == "enrichment"

    sci_chapters = client.get(f"/api/v1/admin/chapters?subject_id={science['id']}", headers=admin_hdr).json()
    sci_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={sci_chapters[0]['id']}", headers=admin_hdr).json()

    # Draft chapter should stay hidden from students
    draft_ch = client.post(
        "/api/v1/admin/chapters",
        headers=admin_hdr,
        json={"subject_id": math["id"], "chapter_number": 2, "title": "Polynomials", "is_published": False},
    )
    assert draft_ch.status_code == 201

    # 3. Register Teacher & Student (with Parent + Maths subject mapping)
    teacher_res = client.post(
        "/api/v1/admin/teachers",
        headers=admin_hdr,
        json={
            "email": "math.teacher@perc.edu",
            "full_name": "Ananya Sharma",
            "employee_code": "T101",
            "subject_expertise": ["Mathematics"],
        },
    )
    assert teacher_res.status_code == 201
    teacher = teacher_res.json()
    teacher_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"}

    student_res = client.post(
        "/api/v1/admin/students",
        headers=admin_hdr,
        json={
            "email": "aarav@perc.edu",
            "full_name": "Aarav Verma",
            "class_id": class_id,
            "academic_year": "2026-2027",
            "batch_name": "Morning Batch",
            "subject_ids": [math["id"]],
            "parent": {
                "email": "rajesh@perc.edu",
                "full_name": "Rajesh Verma",
                "phone": "+919876543210",
                "relationship": "father",
            },
        },
    )
    assert student_res.status_code == 201
    student = student_res.json()
    student_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"}

    # 4. Allocate Teacher ONLY to Student's Mathematics subject (NOT Science)
    alloc_res = client.post(
        "/api/v1/admin/allocations/teacher-student",
        headers=admin_hdr,
        json={
            "teacher_id": teacher["teacher_id"],
            "student_id": student["student_id"],
            "subject_id": math["id"],
            "academic_year": "2026-2027",
        },
    )
    assert alloc_res.status_code == 201

    # 5. Teacher RBAC boundaries: blocked from /admin/* and unassigned Science subject
    assert client.get("/api/v1/admin/students", headers=teacher_hdr).status_code == 403
    assert client.get("/api/v1/admin/classes", headers=student_hdr).status_code == 403

    teacher_students = client.get("/api/v1/teacher/students", headers=teacher_hdr).json()
    assert len(teacher_students) == 1
    assert teacher_students[0]["subject_name"] == "Mathematics"

    teacher_academic = client.get("/api/v1/teacher/academic", headers=teacher_hdr).json()
    assert len(teacher_academic["subjects"]) == 1
    assert teacher_academic["subjects"][0]["code"] == "MATH-10"

    # Teacher cannot upload material for unassigned Science chapter
    unauth_mat = client.post(
        "/api/v1/teacher/materials",
        headers=teacher_hdr,
        json={
            "chapter_id": sci_chapters[0]["id"],
            "title": "Science Notes",
            "material_type": "note",
            "content_body": "Unauthorized",
        },
    )
    assert unauth_mat.status_code == 403

    # Teacher CAN upload material for assigned Math chapter
    auth_mat = client.post(
        "/api/v1/teacher/materials",
        headers=teacher_hdr,
        json={
            "chapter_id": math_chapters[0]["id"],
            "concept_id": math_concepts[0]["id"],
            "title": "FTA Practice Sheet",
            "material_type": "note",
            "content_body": "Prime factorize 140, 156, 3825.",
        },
    )
    assert auth_mat.status_code == 201

    # Teacher cannot mark unassigned Science concept taught
    assert (
        client.post(
            f"/api/v1/teacher/concepts/{sci_concepts[0]['id']}/teaching-status",
            headers=teacher_hdr,
            json={"class_id": class_id, "is_completed": True},
        ).status_code
        == 403
    )

    # Teacher marks Math concept taught -> does NOT create/modify student concept_performance
    taught_res = client.post(
        f"/api/v1/teacher/concepts/{math_concepts[0]['id']}/teaching-status",
        headers=teacher_hdr,
        json={"class_id": class_id, "is_completed": True, "notes": "Covered in class"},
    )
    assert taught_res.status_code == 200
    assert taught_res.json()["is_completed"] is True
    with SessionLocal() as db:
        assert db.scalars(select(ConceptPerformance)).all() == []

    # 6. Student sees only enrolled Math subject & published Real Numbers chapter (NOT draft Polynomials)
    stu_academic = client.get("/api/v1/student/academic", headers=student_hdr).json()
    assert len(stu_academic["subjects"]) == 1
    assert len(stu_academic["chapters"]) == 1
    assert stu_academic["chapters"][0]["title"] == "Real Numbers"

    # 7. Admin maps Science to Student -> Student now sees both subjects
    map_res = client.post(
        "/api/v1/admin/allocations/student-subject",
        headers=admin_hdr,
        json={
            "student_id": student["student_id"],
            "subject_id": science["id"],
            "academic_year": "2026-2027",
        },
    )
    assert map_res.status_code == 201
    stu_academic_after = client.get("/api/v1/student/academic", headers=student_hdr).json()
    assert len(stu_academic_after["subjects"]) == 2
    assert len(stu_academic_after["chapters"]) == 2

    # 8. Admin deactivates Student -> Student immediately loses API access
    deact = client.patch(
        f"/api/v1/admin/students/{student['student_id']}",
        headers=admin_hdr,
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False
    assert client.get("/api/v1/student/academic", headers=student_hdr).status_code == 403
