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
from app.models import (
    ParentProfile,
    SchoolClass,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    User,
)

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _make_token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def client_and_users():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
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
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    with TestingSessionLocal() as db:
        cls = SchoolClass(name="Class 10", board="CBSE", academic_year="2026-2027")
        db.add(cls)
        db.flush()

        math = Subject(class_id=cls.id, name="Mathematics", code="MATH-10")
        db.add(math)
        db.flush()

        admin = User(id=uuid.uuid4(), email="admin@perc.edu", full_name="Admin User", role="admin")
        teacher_u = User(id=uuid.uuid4(), email="teacher@perc.edu", full_name="Teacher User", role="teacher")
        student_u = User(id=uuid.uuid4(), email="student@perc.edu", full_name="Student User", role="student")
        parent_u = User(id=uuid.uuid4(), email="parent@perc.edu", full_name="Parent User", role="parent")
        db.add_all([admin, teacher_u, student_u, parent_u])
        db.flush()

        teacher_p = TeacherProfile(user_id=teacher_u.id, employee_code="T001", subject_expertise=["Mathematics"])
        student_p = StudentProfile(user_id=student_u.id, class_id=cls.id, academic_year="2026-2027", batch_name="Batch A")
        parent_p = ParentProfile(user_id=parent_u.id)
        db.add_all([teacher_p, student_p, parent_p])
        db.flush()

        db.add(StudentParentMapping(student_id=student_p.id, parent_id=parent_p.id, relationship_type="father", is_primary=True))
        db.add(StudentSubjectMapping(student_id=student_p.id, subject_id=math.id, academic_year="2026-2027"))
        db.add(TeacherStudentMapping(teacher_id=teacher_p.id, student_id=student_p.id, subject_id=math.id, academic_year="2026-2027"))
        db.commit()

        users = {"admin": admin.id, "teacher": teacher_u.id, "student": student_u.id, "parent": parent_u.id}

    with TestClient(app) as client:
        yield client, users

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_health_endpoint(client_and_users):
    client, _ = client_and_users
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_auth_required_on_protected_routes(client_and_users):
    client, _ = client_and_users
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/admin/overview").status_code == 401


def test_role_based_access_and_overviews(client_and_users):
    client, users = client_and_users

    # Admin can access admin overview, blocked from student overview
    admin_headers = {"Authorization": f"Bearer {_make_token(users['admin'])}"}
    me = client.get("/api/v1/auth/me", headers=admin_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "admin"

    admin_overview = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert admin_overview.status_code == 200
    assert admin_overview.json()["total_students"] == 1
    assert admin_overview.json()["total_teachers"] == 1
    assert admin_overview.json()["active_batches"] == 1

    assert client.get("/api/v1/student/overview", headers=admin_headers).status_code == 403

    # Teacher overview
    teacher_headers = {"Authorization": f"Bearer {_make_token(users['teacher'])}"}
    teacher_res = client.get("/api/v1/teacher/overview", headers=teacher_headers)
    assert teacher_res.status_code == 200
    assert teacher_res.json()["assigned_students_count"] == 1
    assert client.get("/api/v1/admin/overview", headers=teacher_headers).status_code == 403

    # Student overview
    student_headers = {"Authorization": f"Bearer {_make_token(users['student'])}"}
    student_res = client.get("/api/v1/student/overview", headers=student_headers)
    assert student_res.status_code == 200
    assert student_res.json()["assigned_subjects_count"] == 1
    assert student_res.json()["class_name"] == "Class 10"

    # Parent overview scoped strictly to linked child
    parent_headers = {"Authorization": f"Bearer {_make_token(users['parent'])}"}
    parent_res = client.get("/api/v1/parent/overview", headers=parent_headers)
    assert parent_res.status_code == 200
    assert len(parent_res.json()["children"]) == 1
    assert parent_res.json()["children"][0]["full_name"] == "Student User"
