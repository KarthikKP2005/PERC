import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.ai_doubt import get_doubt_provider_dep
from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Chapter, Concept, Subject, User
from app.services.gemini_service import GeminiProviderError, GeminiResponse

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


class MockGeminiProvider:
    def __init__(self) -> None:
        self.calls: List[Dict] = []
        self.next_error: GeminiProviderError | None = None

    def generate_reply(
        self,
        system_instruction: str,
        history: List[Dict[str, str]],
        user_message: str,
    ) -> GeminiResponse:
        self.calls.append(
            {
                "system_instruction": system_instruction,
                "history": history,
                "user_message": user_message,
            }
        )
        if self.next_error is not None:
            err = self.next_error
            self.next_error = None
            raise err
        return GeminiResponse(
            text="Step 1: Factorize into primes.\nStep 2: Apply Fundamental Theorem of Arithmetic.",
            model="gemini-2.5-flash-mock",
            token_usage={"prompt_tokens": 120, "candidates_tokens": 45, "total_tokens": 165},
        )


@pytest.fixture()
def ai_env():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    provider = MockGeminiProvider()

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
            gemini_api_key="mock-test-key",
            gemini_model="gemini-2.5-flash-mock",
            ai_doubt_rate_limit_per_hour=3,
            ai_doubt_max_context_messages=2,
            ai_doubt_max_message_length=200,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings
    app.dependency_overrides[get_doubt_provider_dep] = lambda: provider

    admin_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(User(id=admin_id, email="admin@perc.edu", full_name="Admin", role="admin"))
        db.commit()

    with TestClient(app) as client:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        cls10_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()["id"]
        cls9_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 9", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()["id"]
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls10_id}", headers=admin_hdr)

        extra_subj = client.post(
            "/api/v1/admin/subjects",
            headers=admin_hdr,
            json={"class_id": cls10_id, "name": "History", "code": "HIST-10"},
        ).json()

        with SessionLocal() as db:
            math = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls10_id), Subject.code == "MATH-10").first()
            sci = db.query(Subject).filter(Subject.class_id == uuid.UUID(cls10_id), Subject.code == "SCI-10").first()
            math_ch = db.query(Chapter).filter(Chapter.subject_id == math.id).first()
            math_c1 = db.query(Concept).filter(Concept.chapter_id == math_ch.id).order_by(Concept.order_index).first()
            math_id, sci_id = str(math.id), str(sci.id)
            math_ch_id, math_c1_id = str(math_ch.id), str(math_c1.id)

        t1 = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Ananya Sharma", "subject_expertise": ["Mathematics"]},
        ).json()
        s1 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student1@perc.edu",
                "full_name": "Aarav Verma",
                "class_id": cls10_id,
                "academic_year": "2026-2027",
                "subject_ids": [math_id, extra_subj["id"]],
            },
        ).json()
        s2 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student2@perc.edu",
                "full_name": "Riya Singh",
                "class_id": cls10_id,
                "academic_year": "2026-2027",
                "subject_ids": [math_id],
            },
        ).json()
        s_cls9 = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "class9@perc.edu",
                "full_name": "Class 9 Student",
                "class_id": cls9_id,
                "academic_year": "2026-2027",
                "subject_ids": [],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": t1["teacher_id"],
                "student_id": s1["student_id"],
                "subject_id": math_id,
                "academic_year": "2026-2027",
            },
        )

        yield {
            "client": client,
            "provider": provider,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(t1['user_id']))}"},
            "s1_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s1['user_id']))}"},
            "s2_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s2['user_id']))}"},
            "s9_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(s_cls9['user_id']))}"},
            "math_id": math_id,
            "sci_id": sci_id,
            "hist_id": extra_subj["id"],
            "math_ch_id": math_ch_id,
            "math_c1_id": math_c1_id,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_ai_doubt_session_workflow_security_limits_and_escalation(ai_env):
    client = ai_env["client"]
    provider: MockGeminiProvider = ai_env["provider"]
    admin_hdr = ai_env["admin_hdr"]
    teacher_hdr = ai_env["teacher_hdr"]
    s1_hdr = ai_env["s1_hdr"]
    s2_hdr = ai_env["s2_hdr"]
    s9_hdr = ai_env["s9_hdr"]

    # 1. Auth & role isolation
    assert client.get("/api/v1/student/ai-doubt/sessions").status_code == 401
    assert client.get("/api/v1/student/ai-doubt/sessions", headers=teacher_hdr).status_code == 403

    # 2. Enrollment, Class 10 & Math/Science scoping
    assert (
        client.post(
            "/api/v1/student/ai-doubt/sessions",
            headers=s1_hdr,
            json={"subject_id": ai_env["sci_id"]},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/student/ai-doubt/sessions",
            headers=s1_hdr,
            json={"subject_id": ai_env["hist_id"]},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/student/ai-doubt/sessions",
            headers=s9_hdr,
            json={"subject_id": ai_env["math_id"]},
        ).status_code
        == 403
    )

    # 3. Create valid Math Concept AI Doubt session
    created = client.post(
        "/api/v1/student/ai-doubt/sessions",
        headers=s1_hdr,
        json={
            "subject_id": ai_env["math_id"],
            "chapter_id": ai_env["math_ch_id"],
            "concept_id": ai_env["math_c1_id"],
        },
    )
    assert created.status_code == 201
    sess_id = created.json()["session"]["id"]
    assert len(created.json()["suggested_prompts"]) == 4

    # 4. Validation: empty and oversized messages rejected
    assert (
        client.post(
            f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
            headers=s1_hdr,
            json={"message": "   "},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
            headers=s1_hdr,
            json={"message": "x" * 250},
        ).status_code
        == 400
    )

    # 5. Send valid doubt -> mocked Gemini receives grounded CBSE Class 10 prompt
    r1 = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Explain prime factorization of 140 step by step."},
    )
    assert r1.status_code == 200
    assert r1.json()["assistant_message"]["model"] == "gemini-2.5-flash-mock"
    assert r1.json()["rate_limit_remaining"] == 2
    assert "CBSE Class 10" in provider.calls[0]["system_instruction"]
    assert "Fundamental Theorem of Arithmetic" in provider.calls[0]["system_instruction"]

    # Follow-up message receives bounded context history
    r2 = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Give me a hint for 156 now."},
    )
    assert r2.status_code == 200
    assert len(provider.calls[1]["history"]) == 2

    # 6. Cross-student access denial on detail, message, escalate, delete
    assert client.get(f"/api/v1/student/ai-doubt/sessions/{sess_id}", headers=s2_hdr).status_code == 403
    assert (
        client.post(
            f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
            headers=s2_hdr,
            json={"message": "Hijack"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/student/ai-doubt/sessions/{sess_id}/escalate",
            headers=s2_hdr,
            json={"doubt_text": "Hijack escalate"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/student/ai-doubt/sessions/{sess_id}", headers=s2_hdr).status_code == 403

    # 7. Provider timeout & quota error handling + error telemetry recording
    provider.next_error = GeminiProviderError(504, "timeout", "AI Doubt Tutor timed out.")
    err_to = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Third valid try before timeout."},
    )
    assert err_to.status_code == 504

    provider.next_error = GeminiProviderError(429, "quota_exceeded", "Quota exceeded.")
    err_quota = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Retry during quota exhaustion."},
    )
    assert err_quota.status_code == 429

    # 8. Rate limit reached after 3 successful student messages/hour
    r3 = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Third successful question."},
    )
    assert r3.status_code == 200 and r3.json()["rate_limit_remaining"] == 0
    r4 = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/messages",
        headers=s1_hdr,
        json={"message": "Fourth question should hit hourly limit."},
    )
    assert r4.status_code == 429

    # 9. Teacher escalation integrates cleanly with topic_doubts
    esc = client.post(
        f"/api/v1/student/ai-doubt/sessions/{sess_id}/escalate",
        headers=s1_hdr,
        json={"doubt_text": "Still confused why 2^2 x 5 x 7 cannot be factored further."},
    )
    assert esc.status_code == 201
    doubt_id = esc.json()["id"]
    t_doubts = client.get("/api/v1/teacher/doubts", headers=teacher_hdr).json()
    assert any(d["id"] == doubt_id for d in t_doubts)
    ans = client.post(
        f"/api/v1/teacher/doubts/{doubt_id}/answer",
        headers=teacher_hdr,
        json={"answer_text": "Because 2, 5, and 7 are all prime numbers."},
    )
    assert ans.status_code == 200 and ans.json()["status"] == "answered"

    # 10. Admin oversight analytics (only admin, aggregate telemetry without private chats)
    assert client.get("/api/v1/admin/ai-doubt/analytics", headers=s1_hdr).status_code == 403
    stats = client.get("/api/v1/admin/ai-doubt/analytics", headers=admin_hdr)
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_sessions"] == 1
    assert body["student_messages"] == 3
    assert body["assistant_messages"] == 3
    assert body["api_errors_count"] == 2
    assert body["quota_failures_count"] == 1
    assert body["total_tokens"] == 165 * 3
    assert "Explain prime factorization" not in str(body)

    # 11. Owner can delete session
    assert client.delete(f"/api/v1/student/ai-doubt/sessions/{sess_id}", headers=s1_hdr).status_code == 204
    assert client.get("/api/v1/student/ai-doubt/sessions", headers=s1_hdr).json() == []
