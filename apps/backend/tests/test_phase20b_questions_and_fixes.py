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
from app.services.cbse_class10_curriculum_data import CBSE_CLASS_10_EXPANSION_CHAPTERS
from app.services.question_seed_service import CBSE_CLASS_10_QUESTIONS
from app.services.syllabus_seed_service import CBSE_CLASS_10_SYLLABUS

TEST_JWT_SECRET = "test-phase20b-super-secret-jwt-key-32-chars"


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


def test_phase20b_audit_corrections_and_400_progressive_questions():
    all_chs = [*CBSE_CLASS_10_SYLLABUS, *CBSE_CLASS_10_EXPANSION_CHAPTERS]
    concept_by_key = {}
    for ch in all_chs:
        for c in ch["concepts"]:
            concept_by_key[(ch["subject_code"], ch["chapter_number"], c["order_index"])] = c

    # 1. Verify the 4 Phase 20A accuracy fixes
    c_stats_mean = concept_by_key[("MATH-10", 13, 1)]
    assert "0–10 (f=3), 10–20 (f=p), 20–30 (f=7) have Mean = 17" in c_stats_mean["examples"][1]["problem"]

    c_enamel = concept_by_key[("SCI-10", 2, 3)]
    assert "Ca10(PO4)6(OH)2" in c_enamel["detailed_explanation"]
    assert "Ca3(PO4)2" not in c_enamel["detailed_explanation"]

    c_sex = concept_by_key[("SCI-10", 8, 2)]
    assert "Mother (44 + XX) x Father (44 + XY)" in c_sex["formulas_definitions"][0]["expression"]

    c_mag = concept_by_key[("SCI-10", 12, 1)]
    assert "Directly above: toward North; Directly below: toward South." == c_mag["examples"][0]["solution"]

    # 2. Verify 400 progressive questions (4 per concept x 100 concepts)
    assert len(CBSE_CLASS_10_QUESTIONS) == 400
    grouped = {}
    for q in CBSE_CLASS_10_QUESTIONS:
        k = (q["subject_code"], q["chapter_number"], q["concept_order"])
        assert k in concept_by_key
        if q["question_type"] == "mcq":
            assert sum(1 for _, _, ok in q["options"] if ok) == 1
        elif q["question_type"] == "numerical":
            float(q["correct_answer"]["value"])
        else:
            assert q["correct_answer"].get("rubric")
        grouped.setdefault(k, []).append(q)

    assert len(grouped) == 100
    for k, items in grouped.items():
        assert len(items) == 4, f"Expected 4 questions for {k}, got {len(items)}"
        diffs = {x["difficulty"] for x in items}
        assert "easy" in diffs and ("medium" in diffs or "hard" in diffs)


def test_phase20b_seed_400_questions_end_to_end_and_idempotency():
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
        db.add(User(id=admin_id, email="admin20b@perc.edu", full_name="Admin 20B", role="admin"))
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
        r_seed1 = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)
        assert r_seed1.status_code == 200
        assert r_seed1.json()["questions_created"] == 400

        r_seed2 = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)
        assert r_seed2.status_code == 200
        assert r_seed2.json()["questions_created"] == 0

    app.dependency_overrides.clear()
