from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
import uuid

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
    Chapter,
    SchoolClass,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    User,
)
from app.services.storage_service import create_signed_material_url

TEST_JWT_SECRET = "test-phase29c-super-secret-jwt-key-32-chars"


def _token(user_id: uuid.UUID) -> str:
    return jwt.encode(
        {
            "sub": str(user_id),
            "aud": "authenticated",
            "iss": "https://example.supabase.co/auth/v1",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_phase29c_teacher_material_inactive_chapter_and_storage_path_security():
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
            supabase_url="https://example.supabase.co",
            supabase_service_role_key="mock-service-role-key-not-real",
            supabase_jwt_secret=TEST_JWT_SECRET,
            supabase_jwt_audience="authenticated",
            supabase_allow_hs256=True,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    ids = {
        "admin": uuid.uuid4(),
        "t1": uuid.uuid4(),
        "t2": uuid.uuid4(),
        "stu": uuid.uuid4(),
        "cls": uuid.uuid4(),
        "math": uuid.uuid4(),
        "sci": uuid.uuid4(),
        "math_ch_active": uuid.uuid4(),
        "math_ch_inactive": uuid.uuid4(),
        "sci_ch_active": uuid.uuid4(),
    }

    with TestingSessionLocal() as db:
        db.add_all(
            [
                User(id=ids["admin"], email="admin29c@perc.edu", full_name="Admin 29C", role="admin"),
                User(id=ids["t1"], email="t1_29c@perc.edu", full_name="Teacher 1", role="teacher"),
                User(id=ids["t2"], email="t2_29c@perc.edu", full_name="Teacher 2", role="teacher"),
                User(id=ids["stu"], email="stu29c@perc.edu", full_name="Student 29C", role="student"),
                SchoolClass(id=ids["cls"], name="Class 10", board="CBSE", academic_year="2026-2027"),
            ]
        )
        db.flush()
        tp1 = TeacherProfile(user_id=ids["t1"], employee_code="T1_29C")
        tp2 = TeacherProfile(user_id=ids["t2"], employee_code="T2_29C")
        sp = StudentProfile(user_id=ids["stu"], class_id=ids["cls"], academic_year="2026-2027")
        db.add_all([tp1, tp2, sp])
        db.flush()

        db.add_all(
            [
                Subject(id=ids["math"], class_id=ids["cls"], name="Math", code="MATH-10", is_active=True),
                Subject(id=ids["sci"], class_id=ids["cls"], name="Science", code="SCI-10", is_active=True),
            ]
        )
        db.flush()
        db.add_all(
            [
                Chapter(
                    id=ids["math_ch_active"],
                    subject_id=ids["math"],
                    chapter_number=1,
                    title="Active Math",
                    is_published=True,
                    is_active=True,
                ),
                Chapter(
                    id=ids["math_ch_inactive"],
                    subject_id=ids["math"],
                    chapter_number=2,
                    title="Inactive Math",
                    is_published=True,
                    is_active=False,
                ),
                Chapter(
                    id=ids["sci_ch_active"],
                    subject_id=ids["sci"],
                    chapter_number=1,
                    title="Active Sci",
                    is_published=True,
                    is_active=True,
                ),
            ]
        )
        db.flush()
        db.add_all(
            [
                StudentSubjectMapping(student_id=sp.id, subject_id=ids["math"], academic_year="2026-2027", is_active=True),
                TeacherStudentMapping(
                    teacher_id=tp1.id, student_id=sp.id, subject_id=ids["math"], academic_year="2026-2027", is_active=True
                ),
                TeacherStudentMapping(
                    teacher_id=tp2.id, student_id=sp.id, subject_id=ids["math"], academic_year="2026-2027", is_active=True
                ),
            ]
        )
        db.commit()

    t1_hdr = {"Authorization": f"Bearer {_token(ids['t1'])}"}
    t2_hdr = {"Authorization": f"Bearer {_token(ids['t2'])}"}
    active_ch = str(ids["math_ch_active"])
    inactive_ch = str(ids["math_ch_inactive"])
    sci_ch = str(ids["sci_ch_active"])

    try:
        with TestClient(app) as client:
            # 1. verify_teacher_can_access_chapter blocks inactive chapter on file upload
            r_inact_upload = client.post(
                "/api/v1/teacher/materials/upload",
                headers=t1_hdr,
                data={"chapter_id": inactive_ch, "title": "Inactive Upload"},
                files={"file": ("notes.pdf", b"%PDF-1.4 ok", "application/pdf")},
            )
            assert r_inact_upload.status_code == 404

            # 2. create_material_teacher blocks inactive chapter
            r_inact_create = client.post(
                "/api/v1/teacher/materials",
                headers=t1_hdr,
                json={
                    "chapter_id": inactive_ch,
                    "title": "Inactive Note",
                    "material_type": "note",
                    "content_body": "Should fail",
                },
            )
            assert r_inact_create.status_code == 404

            # 3. POST /teacher/materials rejects empty, malformed, cross-chapter, traversal, and encoded paths
            bad_paths = [
                "",
                "   ",
                f" {active_ch}/ok.pdf",
                f"/{active_ch}/ok.pdf",
                f"{active_ch}/",
                f"{active_ch}//ok.pdf",
                f"{active_ch}/../{sci_ch}/secret.pdf",
                f"{active_ch}/%2e%2e/{sci_ch}/secret.pdf",
                f"{active_ch}/%252e%252e/secret.pdf",
                f"{active_ch}\\ok.pdf",
                f"{active_ch}/ok.pdf\x00.txt",
                f"https://evil.example/{active_ch}/ok.pdf",
                f"{sci_ch}/other_subject.pdf",
                f"{inactive_ch}/inactive.pdf",
                f"{active_ch}/sub dir/bad space.pdf",
                f"{active_ch}",
            ]
            for bp in bad_paths:
                r_bad = client.post(
                    "/api/v1/teacher/materials",
                    headers=t1_hdr,
                    json={
                        "chapter_id": active_ch,
                        "title": "Bad Storage Path",
                        "material_type": "pdf",
                        "storage_path": bp,
                    },
                )
                assert r_bad.status_code == 400, f"Expected 400 for storage_path={bp!r}, got {r_bad.status_code}"

            # 4. Valid POST /teacher/materials (note with None, PDF with {chapter_id}/{uuid}.pdf)
            r_note = client.post(
                "/api/v1/teacher/materials",
                headers=t1_hdr,
                json={
                    "chapter_id": active_ch,
                    "title": "Valid Note",
                    "material_type": "note",
                    "content_body": "Legitimate note content",
                    "storage_path": None,
                },
            )
            assert r_note.status_code == 201

            valid_path = f"{active_ch}/{uuid.uuid4()}.pdf"
            r_valid = client.post(
                "/api/v1/teacher/materials",
                headers=t1_hdr,
                json={
                    "chapter_id": active_ch,
                    "title": "Valid PDF Material",
                    "material_type": "pdf",
                    "storage_path": valid_path,
                },
            )
            assert r_valid.status_code == 201
            mat_id = r_valid.json()["id"]
            assert r_valid.json()["storage_path"] == valid_path

            # 5. PATCH /teacher/materials/{id} rejects invalid/cross-chapter/traversal storage_path
            for bp in ["", f"{sci_ch}/steal.pdf", f"{active_ch}/../{sci_ch}/steal.pdf", f"{active_ch}/%2e%2e/x.pdf"]:
                r_patch_bad = client.patch(
                    f"/api/v1/teacher/materials/{mat_id}",
                    headers=t1_hdr,
                    json={"storage_path": bp},
                )
                assert r_patch_bad.status_code == 400, f"Expected 400 for PATCH storage_path={bp!r}"

            # 6. PATCH allows updating to another valid path under same chapter_id
            valid_path_v2 = f"{active_ch}/{uuid.uuid4()}.pdf"
            r_patch_ok = client.patch(
                f"/api/v1/teacher/materials/{mat_id}",
                headers=t1_hdr,
                json={"storage_path": valid_path_v2, "title": "Updated PDF Material"},
            )
            assert r_patch_ok.status_code == 200
            assert r_patch_ok.json()["storage_path"] == valid_path_v2

            # 7. Co-teacher T2 (same Math subject) CANNOT modify T1's material row
            r_co_teacher = client.patch(
                f"/api/v1/teacher/materials/{mat_id}",
                headers=t2_hdr,
                json={"title": "Hijacked Title"},
            )
            assert r_co_teacher.status_code == 403

            # 8. Valid upload + signed URL flow still works (mocked httpx, zero network calls)
            mock_resp_upload = MagicMock(status_code=200)
            mock_resp_sign = MagicMock(status_code=200)
            mock_resp_sign.json.return_value = {"signedURL": f"/object/sign/learning-materials/{valid_path_v2}?token=mock"}
            with patch("app.services.storage_service.httpx.Client") as mock_client_cls:
                mock_client = mock_client_cls.return_value.__enter__.return_value
                mock_client.post.return_value = mock_resp_upload
                r_up = client.post(
                    "/api/v1/teacher/materials/upload",
                    headers=t1_hdr,
                    data={"chapter_id": active_ch, "title": "Uploaded PDF"},
                    files={"file": ("lesson.pdf", b"%PDF-1.4 valid bytes", "application/pdf")},
                )
                assert r_up.status_code == 201
                assert r_up.json()["storage_path"].startswith(f"{active_ch}/")

                mock_client.post.return_value = mock_resp_sign
                signed = create_signed_material_url(valid_path_v2, override_settings())
                assert signed is not None and "token=mock" in signed
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
