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
def learning_env():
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
            supabase_url="",
            supabase_service_role_key="",
            supabase_jwt_secret=TEST_JWT_SECRET,
            supabase_jwt_audience="authenticated",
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

        subjects = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjects if s["code"] == "MATH-10")
        science = next(s for s in subjects if s["code"] == "SCI-10")

        math_ch = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()[0]
        sci_ch = client.get(f"/api/v1/admin/chapters?subject_id={science['id']}", headers=admin_hdr).json()[0]
        draft_ch = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math["id"], "chapter_number": 2, "title": "Polynomials", "is_published": False},
        ).json()

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Teacher", "subject_expertise": ["Mathematics"]},
        ).json()

        # Enroll student in Mathematics only (NOT Science)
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
            "math_ch": math_ch,
            "sci_ch": sci_ch,
            "draft_ch": draft_ch,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_structured_learning_content_and_navigation(learning_env):
    client = learning_env["client"]
    student_hdr = learning_env["student_hdr"]
    teacher_hdr = learning_env["teacher_hdr"]
    admin_hdr = learning_env["admin_hdr"]
    math_ch = learning_env["math_ch"]
    sci_ch = learning_env["sci_ch"]
    draft_ch = learning_env["draft_ch"]

    # Teacher publishes one material, admin adds one unpublished material
    pub_mat = client.post(
        "/api/v1/teacher/materials",
        headers=teacher_hdr,
        json={
            "chapter_id": math_ch["id"],
            "title": "Real Numbers Quick Worksheet",
            "material_type": "worksheet",
            "content_body": "Solve Q1-Q5 on prime factorization.",
            "is_published": True,
        },
    ).json()
    unpub_mat = client.post(
        "/api/v1/admin/materials",
        headers=admin_hdr,
        json={
            "chapter_id": math_ch["id"],
            "title": "Internal Teacher Answer Key",
            "material_type": "note",
            "content_body": "Secret answers",
            "is_published": False,
        },
    ).json()

    # Enrolled student opens Real Numbers chapter
    ch_res = client.get(f"/api/v1/student/chapters/{math_ch['id']}", headers=student_hdr)
    assert ch_res.status_code == 200
    body = ch_res.json()
    assert body["subject_name"] == "Mathematics"
    assert len(body["chapter"]["learning_objectives"]) >= 3
    assert len(body["concepts"]) == 4

    # Verify structured content on every concept
    for c in body["concepts"]:
        assert c["simple_explanation"]
        assert c["detailed_explanation"]
        assert len(c["examples"]) >= 1
        assert "steps" in c["examples"][0]
        assert len(c["formulas_definitions"]) >= 1
        assert "expression" in c["formulas_definitions"][0]
        assert c["quick_revision_notes"]

    # Unpublished materials must not leak to students; default seeded material IS present
    mat_ids = [m["id"] for m in body["materials"]]
    assert pub_mat["id"] in mat_ids
    assert unpub_mat["id"] not in mat_ids
    assert any("Core Study & Formula Sheet" in m["title"] for m in body["materials"])

    # Concept prev/next navigation
    c1_id = body["concepts"][0]["id"]
    c2_id = body["concepts"][1]["id"]
    c3_id = body["concepts"][2]["id"]
    c1_detail = client.get(f"/api/v1/student/concepts/{c1_id}", headers=student_hdr).json()
    assert c1_detail["previous_concept_id"] is None
    assert c1_detail["next_concept_id"] == c2_id

    c2_detail = client.get(f"/api/v1/student/concepts/{c2_id}", headers=student_hdr).json()
    assert c2_detail["previous_concept_id"] == c1_id

    # Archiving c2 hides it from student chapter view and skips it in prev/next navigation
    client.patch(
        f"/api/v1/admin/concepts/{c2_id}",
        headers=admin_hdr,
        json={"syllabus_status": "archived"},
    )
    assert client.get(f"/api/v1/student/concepts/{c2_id}", headers=student_hdr).status_code == 404
    ch_after_archive = client.get(f"/api/v1/student/chapters/{math_ch['id']}", headers=student_hdr).json()
    assert len(ch_after_archive["concepts"]) == 3
    c1_after_archive = client.get(f"/api/v1/student/concepts/{c1_id}", headers=student_hdr).json()
    assert c1_after_archive["next_concept_id"] == c3_id

    # Material access checks
    assert client.get(f"/api/v1/student/materials/{pub_mat['id']}/access", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/materials/{unpub_mat['id']}/access", headers=student_hdr).status_code == 404

    # Access isolation: unenrolled Science chapter & draft chapter blocked
    assert client.get(f"/api/v1/student/chapters/{sci_ch['id']}", headers=student_hdr).status_code == 403
    assert client.get(f"/api/v1/student/chapters/{draft_ch['id']}", headers=student_hdr).status_code == 404


def test_teacher_file_upload_permissions_and_validation(learning_env):
    client = learning_env["client"]
    teacher_hdr = learning_env["teacher_hdr"]
    math_ch = learning_env["math_ch"]
    sci_ch = learning_env["sci_ch"]

    # Unassigned subject upload returns 403
    unauth = client.post(
        "/api/v1/teacher/materials/upload",
        headers=teacher_hdr,
        data={"chapter_id": sci_ch["id"], "title": "Science PDF"},
        files={"file": ("notes.pdf", b"%PDF-1.4 test", "application/pdf")},
    )
    assert unauth.status_code == 403

    # Disallowed extension returns 400
    bad_ext = client.post(
        "/api/v1/teacher/materials/upload",
        headers=teacher_hdr,
        data={"chapter_id": math_ch["id"], "title": "Bad File"},
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Valid extension when Supabase Storage is unconfigured returns clean 503
    no_storage = client.post(
        "/api/v1/teacher/materials/upload",
        headers=teacher_hdr,
        data={"chapter_id": math_ch["id"], "title": "Valid PDF"},
        files={"file": ("notes.pdf", b"%PDF-1.4 test", "application/pdf")},
    )
    assert no_storage.status_code == 503
