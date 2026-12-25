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
from app.models import User

TEST_SECRET = "unit-test-secret-key-at-least-32-bytes"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    return jwt.encode(payload, TEST_SECRET, algorithm="HS256")


def _make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def _override_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    test_settings = Settings(
        database_url="sqlite://",
        supabase_jwt_secret=TEST_SECRET,
        gemini_api_key="fake-primary-key",
        gemini_api_key_fallback="fake-fallback-key",
        smtp_username="sender@gmail.com",
        smtp_app_password="abcd efgh ijkl mnop",
    )

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    admin_id = uuid.uuid4()
    student_id = uuid.uuid4()
    with TestingSessionLocal() as db:
        db.add_all(
            [
                User(id=admin_id, email="admin@gmail.com", full_name="Primary Admin", role="admin", is_active=True),
                User(id=student_id, email="stu@perc.edu", full_name="Student", role="student", is_active=True),
            ]
        )
        db.commit()

    return TestClient(app), admin_id, student_id


def test_admin_settings_and_otp_add_admin_flow():
    admin_settings._PENDING_ADMIN_OTPS.clear()
    client, admin_id, student_id = _make_client()
    try:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        stu_hdr = {"Authorization": f"Bearer {_token(student_id)}"}

        # Non-admin denied
        assert client.get("/api/v1/admin/admins", headers=stu_hdr).status_code == 403
        assert client.get("/api/v1/admin/settings/status", headers=stu_hdr).status_code == 403

        # Status returns booleans only, never raw secrets
        st_res = client.get("/api/v1/admin/settings/status", headers=admin_hdr)
        assert st_res.status_code == 200
        body = st_res.json()
        assert body["student_ai_configured"] is True
        assert body["student_ai_fallback_configured"] is True
        assert body["gmail_otp_configured"] is True
        assert "fake-primary-key" not in str(body)
        assert "abcd" not in str(body)

        # Wrong password rejected
        with patch.object(admin_settings, "verify_supabase_password", return_value=False):
            r = client.post(
                "/api/v1/admin/admins/request-otp",
                headers=admin_hdr,
                json={"current_admin_password": "wrong-password"},
            )
            assert r.status_code == 403

        # Valid password sends OTP via SMTP (captured by mock)
        captured = {}

        def _fake_send(to_email, otp_code, settings, purpose=""):
            captured["to"] = to_email
            captured["otp"] = otp_code

        with (
            patch.object(admin_settings, "verify_supabase_password", return_value=True),
            patch.object(admin_settings, "send_gmail_otp_email", side_effect=_fake_send),
        ):
            r = client.post(
                "/api/v1/admin/admins/request-otp",
                headers=admin_hdr,
                json={"current_admin_password": "correct-password"},
            )
            assert r.status_code == 200
            assert r.json()["sent"] is True
            assert "otp" not in r.json()
            assert captured["to"] == "admin@gmail.com"
            assert len(captured["otp"]) == 6

        # Wrong OTP rejected
        with patch.object(admin_settings, "verify_supabase_password", return_value=True):
            bad = client.post(
                "/api/v1/admin/admins",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": "000000" if captured["otp"] != "000000" else "999999",
                    "full_name": "Second Admin",
                    "email": "admin2@perc.edu",
                    "password": "StrongPassword123",
                },
            )
            assert bad.status_code == 400

            # Correct OTP creates new admin
            ok = client.post(
                "/api/v1/admin/admins",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": captured["otp"],
                    "full_name": "Second Admin",
                    "email": "admin2@perc.edu",
                    "password": "StrongPassword123",
                },
            )
            assert ok.status_code == 201
            assert ok.json()["email"] == "admin2@perc.edu"

            # Single-use OTP cannot be replayed
            replay = client.post(
                "/api/v1/admin/admins",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": captured["otp"],
                    "full_name": "Third Admin",
                    "email": "admin3@perc.edu",
                    "password": "StrongPassword123",
                },
            )
            assert replay.status_code == 400

        admins_res = client.get("/api/v1/admin/admins", headers=admin_hdr)
        assert admins_res.status_code == 200
        admins_list = admins_res.json()
        assert len(admins_list) == 2
        second_admin_id = next(a["id"] for a in admins_list if a["email"] == "admin2@perc.edu")

        # Self-deletion is blocked
        with patch.object(admin_settings, "verify_supabase_password", return_value=True):
            self_del = client.post(
                f"/api/v1/admin/admins/{admin_id}/request-delete-otp",
                headers=admin_hdr,
                json={"current_admin_password": "correct-password"},
            )
            assert self_del.status_code == 400

        # Non-admin cannot request delete OTP
        assert (
            client.post(
                f"/api/v1/admin/admins/{second_admin_id}/request-delete-otp",
                headers=stu_hdr,
                json={"current_admin_password": "correct-password"},
            ).status_code
            == 403
        )

        # Request target-scoped delete OTP for second admin
        del_captured = {}

        def _fake_del_send(to_email, otp_code, settings, purpose=""):
            del_captured["to"] = to_email
            del_captured["otp"] = otp_code
            del_captured["purpose"] = purpose

        with (
            patch.object(admin_settings, "verify_supabase_password", return_value=True),
            patch.object(admin_settings, "send_gmail_otp_email", side_effect=_fake_del_send),
        ):
            r_del_otp = client.post(
                f"/api/v1/admin/admins/{second_admin_id}/request-delete-otp",
                headers=admin_hdr,
                json={"current_admin_password": "correct-password"},
            )
            assert r_del_otp.status_code == 200
            assert "admin2@perc.edu" in del_captured["purpose"]

        # Delete OTP cannot be cross-replayed to create another admin!
        with patch.object(admin_settings, "verify_supabase_password", return_value=True):
            cross = client.post(
                "/api/v1/admin/admins",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": del_captured["otp"],
                    "full_name": "Sneaky Admin",
                    "email": "sneaky@perc.edu",
                    "password": "StrongPassword123",
                },
            )
            assert cross.status_code == 400

            # Wrong OTP rejected
            bad_del = client.post(
                f"/api/v1/admin/admins/{second_admin_id}/delete",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": "000000" if del_captured["otp"] != "000000" else "999999",
                },
            )
            assert bad_del.status_code == 400

            # Valid password + target-scoped OTP deletes the other admin
            ok_del = client.post(
                f"/api/v1/admin/admins/{second_admin_id}/delete",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": del_captured["otp"],
                },
            )
            assert ok_del.status_code == 200
            assert ok_del.json()["deleted"] is True

            # Single-use OTP cannot be replayed
            replay_del = client.post(
                f"/api/v1/admin/admins/{second_admin_id}/delete",
                headers=admin_hdr,
                json={
                    "current_admin_password": "correct-password",
                    "otp_code": del_captured["otp"],
                },
            )
            assert replay_del.status_code == 404

        assert len(client.get("/api/v1/admin/admins", headers=admin_hdr).json()) == 1
    finally:
        admin_settings._PENDING_ADMIN_OTPS.clear()
        app.dependency_overrides.clear()


def test_multi_gemini_fallback_key_rotation():
    import json
    from types import SimpleNamespace
    import pytest
    from google.genai import errors as genai_errors
    from app.services.gemini_service import (
        GeminiProviderError,
        GoogleGenAIDoubtProvider,
        GoogleGenAIQuestionGenerator,
    )

    s = Settings(
        gemini_api_key="stu-1",
        gemini_api_key_2="stu-2",
        gemini_api_key_3="stu-3",
        gemini_api_key_4="stu-4",
        gemini_api_key_5="stu-5",
        gemini_api_key_6="stu-6",
        gemini_question_gen_api_key="adm-1",
        gemini_question_gen_api_key_2="adm-2",
        gemini_question_gen_api_key_3="adm-3",
        gemini_question_gen_api_key_4="adm-4",
    )
    assert s.student_gemini_keys() == ["stu-1", "stu-2", "stu-3", "stu-4", "stu-5", "stu-6"]
    assert s.admin_qgen_gemini_keys() == ["adm-1", "adm-2", "adm-3", "adm-4"]

    # 1) Student 6-key mixed-error flow: 429 -> 400 API_KEY_INVALID -> 403 -> 503 -> TimeoutError -> success
    stu_calls = []

    class _FakeStudentModels:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kwargs):
            stu_calls.append(self.key)
            if self.key == "stu-1":
                e = genai_errors.APIError(429, {"error": {"message": "quota exceeded"}})
                e.code = 429
                raise e
            if self.key == "stu-2":
                e = genai_errors.APIError(400, {"error": {"message": "API key not valid"}})
                e.code = 400
                raise e
            if self.key == "stu-3":
                e = genai_errors.APIError(403, {"error": {"message": "permission denied"}})
                e.code = 403
                raise e
            if self.key == "stu-4":
                e = genai_errors.APIError(503, {"error": {"message": "service unavailable"}})
                e.code = 503
                raise e
            if self.key == "stu-5":
                raise TimeoutError("request timed out")
            return SimpleNamespace(text="Fallback reply ok", usage_metadata=None)

    class _FakeStudentClient:
        def __init__(self, api_key, http_options=None):
            self.models = _FakeStudentModels(api_key)

    with patch("app.services.gemini_service.genai.Client", _FakeStudentClient):
        res = GoogleGenAIDoubtProvider(s).generate_reply("sys", [], "hello")
        assert res.text == "Fallback reply ok"
        assert stu_calls == ["stu-1", "stu-2", "stu-3", "stu-4", "stu-5", "stu-6"]

    # 2) Admin 4-key flow: 429 -> 401 -> 500 -> success
    adm_calls = []
    valid_batch_json = json.dumps(
        {
            "questions": [
                {
                    "prompt": "What is 2 + 2?",
                    "options": [
                        {"option_label": "A", "option_text": "3", "is_correct": False},
                        {"option_label": "B", "option_text": "4", "is_correct": True},
                        {"option_label": "C", "option_text": "5", "is_correct": False},
                        {"option_label": "D", "option_text": "6", "is_correct": False},
                    ],
                    "numeric_answer": None,
                    "short_solution": "2 + 2 equals 4.",
                }
            ]
        }
    )

    class _FakeAdminModels:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kwargs):
            adm_calls.append(self.key)
            if self.key == "adm-1":
                e = genai_errors.APIError(429, {"error": {"message": "quota exceeded"}})
                e.code = 429
                raise e
            if self.key == "adm-2":
                e = genai_errors.APIError(401, {"error": {"message": "unauthorized"}})
                e.code = 401
                raise e
            if self.key == "adm-3":
                e = genai_errors.APIError(500, {"error": {"message": "internal error"}})
                e.code = 500
                raise e
            return SimpleNamespace(text=valid_batch_json, usage_metadata=None)

    class _FakeAdminClient:
        def __init__(self, api_key, http_options=None):
            self.models = _FakeAdminModels(api_key)

    with patch("app.services.gemini_service.genai.Client", _FakeAdminClient):
        qres = GoogleGenAIQuestionGenerator(s).generate_questions(
            subject_name="Maths",
            chapter_title="Real Numbers",
            concept_title="Addition",
            grounding_text="Basic addition",
            question_type="mcq",
            difficulty="easy",
            count=1,
        )
        assert len(qres.questions) == 1
        assert adm_calls == ["adm-1", "adm-2", "adm-3", "adm-4"]

    # 3) All keys exhausted -> clean 429 GeminiProviderError
    all_429_calls = []

    class _Always429Models:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kwargs):
            all_429_calls.append(self.key)
            e = genai_errors.APIError(429, {"error": {"message": "quota exceeded"}})
            e.code = 429
            raise e

    class _Always429Client:
        def __init__(self, api_key, http_options=None):
            self.models = _Always429Models(api_key)

    with patch("app.services.gemini_service.genai.Client", _Always429Client):
        with pytest.raises(GeminiProviderError) as exc_info:
            GoogleGenAIDoubtProvider(s).generate_reply("sys", [], "hello")
        assert exc_info.value.status_code == 429
        assert all_429_calls == ["stu-1", "stu-2", "stu-3", "stu-4", "stu-5", "stu-6"]

    # 4) Non-key 400 (e.g., bad model argument) stops on slot 1 without wasting backups
    bad_req_calls = []

    class _BadModelModels:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kwargs):
            bad_req_calls.append(self.key)
            e = genai_errors.APIError(400, {"error": {"message": "Unsupported model config"}})
            e.code = 400
            raise e

    class _BadModelClient:
        def __init__(self, api_key, http_options=None):
            self.models = _BadModelModels(api_key)

    with patch("app.services.gemini_service.genai.Client", _BadModelClient):
        with pytest.raises(GeminiProviderError) as exc_info:
            GoogleGenAIDoubtProvider(s).generate_reply("sys", [], "hello")
        assert exc_info.value.status_code == 503
        assert bad_req_calls == ["stu-1"]
