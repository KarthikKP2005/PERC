import base64
import json
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1 import admin_settings
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import (
    Chapter,
    Concept,
    Notification,
    ParentProfile,
    SchoolClass,
    StudentParentMapping,
    StudentProfile,
    StudentSubjectMapping,
    Subject,
    TeacherProfile,
    TeacherStudentMapping,
    Test,
    TopicDoubt,
    User,
)

TEST_SECRET = "phase32-test-jwt-secret-key-min-32-bytes"


def _jwt(sub: str | None, *, exp_delta_sec: int = 1800, secret: str = TEST_SECRET, aud=None, iss=None, extra=None) -> str:
    payload = {}
    if sub is not None:
        payload["sub"] = sub
    payload["exp"] = datetime.now(timezone.utc) + timedelta(seconds=exp_delta_sec)
    if aud is not None:
        payload["aud"] = aud
    if iss is not None:
        payload["iss"] = iss
    if extra:
        payload.update(extra)
    return jwt.encode(payload, secret, algorithm="HS256")


def _build_fixture(settings_override: Settings | None = None):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def _override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    settings = settings_override or Settings(
        database_url="sqlite://",
        supabase_jwt_secret=TEST_SECRET,
        smtp_username="sender@gmail.com",
        smtp_app_password="abcd efgh ijkl mnop",
    )
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_settings] = lambda: settings

    ids = {
        k: uuid.uuid4()
        for k in (
            "admin",
            "teacher_a",
            "teacher_b",
            "student_a",
            "student_b",
            "inactive_stu",
            "parent_a",
            "parent_b",
            "cls",
            "subj_math",
            "ch_math",
            "con_math",
            "test_b",
            "test_a",
            "doubt_b",
            "notif_b",
        )
    }

    with SessionLocal() as db:
        db.add_all(
            [
                User(id=ids["admin"], email="admin32@perc.edu", full_name="Admin 32", role="admin", is_active=True),
                User(id=ids["teacher_a"], email="ta32@perc.edu", full_name="Teacher A", role="teacher", is_active=True),
                User(id=ids["teacher_b"], email="tb32@perc.edu", full_name="Teacher B", role="teacher", is_active=True),
                User(id=ids["student_a"], email="sa32@perc.edu", full_name="Student A", role="student", is_active=True),
                User(id=ids["student_b"], email="sb32@perc.edu", full_name="Student B", role="student", is_active=True),
                User(id=ids["inactive_stu"], email="in32@perc.edu", full_name="Inactive", role="student", is_active=False),
                User(id=ids["parent_a"], email="pa32@perc.edu", full_name="Parent A", role="parent", is_active=True),
                User(id=ids["parent_b"], email="pb32@perc.edu", full_name="Parent B", role="parent", is_active=True),
            ]
        )
        db.add(SchoolClass(id=ids["cls"], name="Class 10", board="CBSE", academic_year="2026-2027"))
        db.flush()

        tp_a = TeacherProfile(user_id=ids["teacher_a"], employee_code="TA32")
        tp_b = TeacherProfile(user_id=ids["teacher_b"], employee_code="TB32")
        sp_a = StudentProfile(user_id=ids["student_a"], class_id=ids["cls"], academic_year="2026-2027")
        sp_b = StudentProfile(user_id=ids["student_b"], class_id=ids["cls"], academic_year="2026-2027")
        pp_a = ParentProfile(user_id=ids["parent_a"])
        pp_b = ParentProfile(user_id=ids["parent_b"])
        db.add_all([tp_a, tp_b, sp_a, sp_b, pp_a, pp_b])
        db.flush()

        ids["sp_a_id"] = sp_a.id
        ids["sp_b_id"] = sp_b.id

        db.add(Subject(id=ids["subj_math"], class_id=ids["cls"], name="Maths", code="M32", is_active=True))
        db.flush()
        db.add(Chapter(id=ids["ch_math"], subject_id=ids["subj_math"], chapter_number=1, title="Real Numbers", is_published=True, is_active=True))
        db.flush()
        db.add(
            Concept(
                id=ids["con_math"],
                chapter_id=ids["ch_math"],
                order_index=1,
                title="Euclid Lemma",
                simple_explanation="Simple",
                detailed_explanation="Detailed",
                quick_revision_notes="Notes",
                is_active=True,
            )
        )
        db.flush()

        # Teacher A -> Student A only; Teacher B -> Student B only
        db.add_all(
            [
                StudentSubjectMapping(student_id=sp_a.id, subject_id=ids["subj_math"], academic_year="2026-2027", is_active=True),
                StudentSubjectMapping(student_id=sp_b.id, subject_id=ids["subj_math"], academic_year="2026-2027", is_active=True),
                TeacherStudentMapping(teacher_id=tp_a.id, student_id=sp_a.id, subject_id=ids["subj_math"], academic_year="2026-2027", is_active=True),
                TeacherStudentMapping(teacher_id=tp_b.id, student_id=sp_b.id, subject_id=ids["subj_math"], academic_year="2026-2027", is_active=True),
                StudentParentMapping(student_id=sp_a.id, parent_id=pp_a.id, relationship_type="father", is_primary=True),
                StudentParentMapping(student_id=sp_b.id, parent_id=pp_b.id, relationship_type="mother", is_primary=True),
                Test(id=ids["test_a"], teacher_id=tp_a.id, subject_id=ids["subj_math"], chapter_id=ids["ch_math"], title="Test A", duration_minutes=20, total_marks=10, status="published"),
                Test(id=ids["test_b"], teacher_id=tp_b.id, subject_id=ids["subj_math"], chapter_id=ids["ch_math"], title="Test B", duration_minutes=20, total_marks=10, status="published"),
                TopicDoubt(id=ids["doubt_b"], student_id=sp_b.id, subject_id=ids["subj_math"], chapter_id=ids["ch_math"], concept_id=ids["con_math"], doubt_text="Student B private doubt", status="open"),
                Notification(id=ids["notif_b"], recipient_user_id=ids["student_b"], type="exam_reminder", title="Private", body="Body"),
            ]
        )
        db.commit()

    return TestClient(app), ids


def test_phase32_jwt_and_account_state_matrix():
    # Strict JWT config (aud + iss + HS256 downgrade guard)
    strict = Settings(
        database_url="sqlite://",
        supabase_url="https://example.supabase.co",
        supabase_jwt_audience="authenticated",
        supabase_jwt_secret=TEST_SECRET,
        supabase_allow_hs256=False,
    )
    client, ids = _build_fixture(strict)
    try:
        # 1) Missing token -> 401
        assert client.get("/api/v1/auth/me").status_code == 401
        # 2) Malformed token -> 401
        assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401
        # 3) alg=none token -> 401
        hdr = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).decode().rstrip("=")
        pld = base64.urlsafe_b64encode(json.dumps({"sub": str(ids["admin"])}).encode()).decode().rstrip("=")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {hdr}.{pld}."}).status_code == 401
        # 4) HS256 downgrade rejected when supabase_url set and allow_hs256=False -> 401
        hs_tok = _jwt(str(ids["admin"]), aud="authenticated", iss="https://example.supabase.co/auth/v1")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {hs_tok}"}).status_code == 401
    finally:
        app.dependency_overrides.clear()

    # Standard HS256 offline mode: test expiration, signature, aud/iss, inactive, deleted, role spoofing
    cfg = Settings(
        database_url="sqlite://",
        supabase_jwt_secret=TEST_SECRET,
        supabase_jwt_audience="authenticated",
    )
    client, ids = _build_fixture(cfg)
    try:
        # Expired -> 401
        exp_tok = _jwt(str(ids["student_a"]), exp_delta_sec=-10, aud="authenticated")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {exp_tok}"}).status_code == 401
        # Wrong signature -> 401
        bad_sig = _jwt(str(ids["student_a"]), secret="wrong-secret-key-at-least-32-bytes", aud="authenticated")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_sig}"}).status_code == 401
        # Wrong audience -> 401
        bad_aud = _jwt(str(ids["student_a"]), aud="anon")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_aud}"}).status_code == 401
        # Missing sub -> 401
        no_sub = _jwt(None, aud="authenticated")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {no_sub}"}).status_code == 401
        # Inactive user -> 403
        inact_tok = _jwt(str(ids["inactive_stu"]), aud="authenticated")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {inact_tok}"}).status_code == 403
        # Deleted user -> 403
        del_tok = _jwt(str(uuid.uuid4()), aud="authenticated")
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {del_tok}"}).status_code == 403
        # Client-spoofed role claim ignored; DB role wins
        spoof_tok = _jwt(str(ids["student_a"]), aud="authenticated", extra={"role": "admin", "user_metadata": {"role": "admin"}})
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {spoof_tok}"})
        assert me.status_code == 200
        assert me.json()["role"] == "student"
        assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {spoof_tok}"}).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_phase32_cross_role_rbac_and_idor_matrix():
    client, ids = _build_fixture()
    try:
        h = {
            r: {"Authorization": f"Bearer {_jwt(str(ids[r]))}"}
            for r in ("admin", "teacher_a", "student_a", "parent_a")
        }

        # Admin-only endpoints reject teacher, student, parent
        for path in (
            "/api/v1/admin/overview",
            "/api/v1/admin/students",
            "/api/v1/admin/teachers",
            "/api/v1/admin/admins",
            "/api/v1/admin/settings/status",
            "/api/v1/admin/doubts",
            "/api/v1/admin/ai-doubt/analytics",
            "/api/v1/admin/analytics/overview",
            "/api/v1/admin/reports",
        ):
            assert client.get(path, headers=h["admin"]).status_code == 200, path
            for non_admin in ("teacher_a", "student_a", "parent_a"):
                assert client.get(path, headers=h[non_admin]).status_code == 403, f"{non_admin} -> {path}"

        # Role namespace isolation
        for denied in ("admin", "student_a", "parent_a"):
            assert client.get("/api/v1/teacher/overview", headers=h[denied]).status_code == 403
        for denied in ("admin", "teacher_a", "parent_a"):
            assert client.get("/api/v1/student/overview", headers=h[denied]).status_code == 403
        for denied in ("admin", "teacher_a", "student_a"):
            assert client.get("/api/v1/parent/overview", headers=h[denied]).status_code == 403

        # Student A IDOR against Student B doubt & notification
        assert client.get(f"/api/v1/student/doubts/{ids['doubt_b']}", headers=h["student_a"]).status_code == 403
        assert client.post(
            f"/api/v1/student/doubts/{ids['doubt_b']}/messages",
            headers=h["student_a"],
            json={"message_text": "tamper attempt"},
        ).status_code == 403
        assert client.post(
            f"/api/v1/student/doubts/{ids['doubt_b']}/read",
            headers=h["student_a"],
        ).status_code == 403
        assert client.post(
            f"/api/v1/notifications/{ids['notif_b']}/read",
            headers=h["student_a"],
        ).status_code == 403

        # Parent A IDOR against unlinked Student B
        for suffix in ("progress", "attendance", "reports"):
            assert client.get(
                f"/api/v1/parent/children/{ids['sp_b_id']}/{suffix}",
                headers=h["parent_a"],
            ).status_code == 403
            assert client.get(
                f"/api/v1/parent/children/{ids['sp_a_id']}/{suffix}",
                headers=h["parent_a"],
            ).status_code == 200

        # Teacher A IDOR against unassigned Student B & Teacher B's test
        assert client.get(f"/api/v1/teacher/analytics/students/{ids['sp_b_id']}", headers=h["teacher_a"]).status_code == 403
        assert client.get(f"/api/v1/teacher/attendance/{ids['sp_b_id']}", headers=h["teacher_a"]).status_code == 403
        assert client.post(f"/api/v1/teacher/reports/pdf/{ids['sp_b_id']}", headers=h["teacher_a"]).status_code == 403
        assert client.get(f"/api/v1/teacher/tests/{ids['test_b']}", headers=h["teacher_a"]).status_code == 403
        assert client.post(
            f"/api/v1/teacher/tests/{ids['test_b']}/assign-students",
            headers=h["teacher_a"],
            json={"student_ids": [str(ids["sp_a_id"])]},
        ).status_code == 403
        # Teacher A cannot assign their own test to unassigned Student B
        assert client.post(
            f"/api/v1/teacher/tests/{ids['test_a']}/assign-students",
            headers=h["teacher_a"],
            json={"student_ids": [str(ids["sp_b_id"])]},
        ).status_code == 403
        # Teacher A CAN assign their own test to assigned Student A (verifies recipient_user_id fix!)
        assign_ok = client.post(
            f"/api/v1/teacher/tests/{ids['test_a']}/assign-students",
            headers=h["teacher_a"],
            json={"student_ids": [str(ids["sp_a_id"])], "due_days": 5},
        )
        assert assign_ok.status_code == 200
        assert assign_ok.json()["assigned_count"] == 1
    finally:
        app.dependency_overrides.clear()


def test_phase32_admin_otp_concurrent_request_protection():
    admin_settings._PENDING_ADMIN_OTPS.clear()
    client, ids = _build_fixture()
    try:
        admin_hdr = {"Authorization": f"Bearer {_jwt(str(ids['admin']))}"}
        send_count = 0
        count_lock = threading.Lock()
        barrier = threading.Barrier(2)
        statuses = []

        def _slow_send(to_email, otp_code, settings, purpose=""):
            nonlocal send_count
            time.sleep(0.25)
            with count_lock:
                send_count += 1

        def _worker():
            barrier.wait()
            r = client.post(
                "/api/v1/admin/admins/request-otp",
                headers=admin_hdr,
                json={"current_admin_password": "correct-password"},
            )
            with count_lock:
                statuses.append(r.status_code)

        with (
            patch.object(admin_settings, "verify_supabase_password", return_value=True),
            patch.object(admin_settings, "send_gmail_otp_email", side_effect=_slow_send),
        ):
            t1 = threading.Thread(target=_worker)
            t2 = threading.Thread(target=_worker)
            t1.start()
            t2.start()
            t1.join()
            t2.join()

        assert sorted(statuses) == [200, 429]
        assert send_count == 1
    finally:
        admin_settings._PENDING_ADMIN_OTPS.clear()
        app.dependency_overrides.clear()
