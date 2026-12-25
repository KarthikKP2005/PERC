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
from app.services.question_seed_service import CBSE_CLASS_10_QUESTIONS

TEST_JWT_SECRET = "test-phase22-super-secret-jwt-key-32-chars"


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


def test_phase22_400_question_bank_structural_and_progression_audit():
    assert len(CBSE_CLASS_10_QUESTIONS) == 400
    math_qs = [q for q in CBSE_CLASS_10_QUESTIONS if q["subject_code"] == "MATH-10"]
    sci_qs = [q for q in CBSE_CLASS_10_QUESTIONS if q["subject_code"] == "SCI-10"]
    assert len(math_qs) == 196
    assert len(sci_qs) == 204

    seen_prompts = set()
    by_concept = {}
    for q in CBSE_CLASS_10_QUESTIONS:
        key = (q["subject_code"], q["chapter_number"], q["concept_order"])
        identity = (*key, q["prompt"])
        assert identity not in seen_prompts
        seen_prompts.add(identity)
        by_concept.setdefault(key, []).append(q)

        if q["question_type"] == "mcq":
            opts = q["options"]
            assert len(opts) >= 2
            assert sum(1 for _, _, ok in opts if ok) == 1
            texts = [t.strip().lower() for _, t, _ in opts]
            assert len(texts) == len(set(texts))
        elif q["question_type"] == "numerical":
            float(q["correct_answer"]["value"])
            assert q.get("numeric_tolerance", 0.01) >= 0
        else:
            assert q["correct_answer"].get("rubric")

    assert len(by_concept) == 100
    for key, items in by_concept.items():
        assert len(items) == 4
        diffs = {x["difficulty"] for x in items}
        assert "easy" in diffs and ("medium" in diffs or "hard" in diffs), f"Missing progression in {key}"


def test_phase22_blueprint_shortfall_archived_exclusion_and_rbac():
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
        db.add(User(id=admin_id, email="admin22@perc.edu", full_name="Admin 22", role="admin"))
        db.commit()

    admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
    with TestClient(app) as client:
        cls_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()["id"]
        client.post(f"/api/v1/admin/syllabus/expand-cbse-10/{cls_id}", headers=admin_hdr)
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)

        subjs = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjs if s["code"] == "MATH-10")
        math_chs = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
        math_ch2 = next(c for c in math_chs if c["chapter_number"] == 2)  # 3 concepts x 4 = 12 Qs (3 easy, 6 medium, 3 hard)

        t1 = client.post("/api/v1/admin/teachers", headers=admin_hdr, json={"email": "t22a@perc.edu", "full_name": "T22A"}).json()
        t2 = client.post("/api/v1/admin/teachers", headers=admin_hdr, json={"email": "t22b@perc.edu", "full_name": "T22B"}).json()
        stu = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "s22@perc.edu",
                "full_name": "S22",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"]],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={"teacher_id": t1["teacher_id"], "student_id": stu["student_id"], "subject_id": math["id"], "academic_year": "2026-2027"},
        )
        t1_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(t1['user_id']))}"}
        t2_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(t2['user_id']))}"}

        # 1. Per-difficulty shortfall must fail explicitly (Ch 2 has only 3 easy Qs; requesting 5 easy must return 400)
        r_short = client.post(
            "/api/v1/admin/tests/auto-assemble",
            headers=admin_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Over-requested Easy Set",
                "test_type": "weekly",
                "duration_minutes": 20,
                "easy_count": 5,
                "medium_count": 0,
                "hard_count": 0,
            },
        )
        assert r_short.status_code == 400
        assert "easy: requested 5, available 3" in r_short.json()["detail"]

        # 2. Concept distribution: requesting 3 easy in Ch 2 picks 1 from each of the 3 concepts, zero duplicates
        r_dist = client.post(
            "/api/v1/admin/tests/auto-assemble",
            headers=admin_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Balanced Easy Set",
                "test_type": "weekly",
                "duration_minutes": 15,
                "easy_count": 3,
                "medium_count": 0,
                "hard_count": 0,
            },
        )
        assert r_dist.status_code == 201
        qs = r_dist.json()["questions"]
        assert len({q["concept_id"] for q in qs}) == 3
        assert len({q["id"] for q in qs}) == 3

        # 3. Archived question is excluded from blueprint assembly
        client.post(f"/api/v1/admin/questions/{qs[0]['id']}/archive", headers=admin_hdr)
        r_after_arch = client.post(
            "/api/v1/admin/tests/auto-assemble",
            headers=admin_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "Should Fail After Archive",
                "test_type": "weekly",
                "duration_minutes": 15,
                "easy_count": 3,
                "medium_count": 0,
                "hard_count": 0,
            },
        )
        assert r_after_arch.status_code == 400
        assert "easy: requested 3, available 2" in r_after_arch.json()["detail"]

        # 4. Teacher manual question creation & ownership isolation
        r_tq = client.post(
            "/api/v1/teacher/questions",
            headers=t1_hdr,
            json={
                "concept_id": qs[0]["concept_id"],
                "question_type": "numerical",
                "difficulty": "medium",
                "prompt": "Find the sum of zeros of x^2 - 7x + 10.",
                "correct_answer": {"value": 7},
                "explanation": "-b/a = 7",
                "marks": 2.0,
            },
        )
        assert r_tq.status_code == 201

        r_t1_set = client.post(
            "/api/v1/teacher/tests/auto-assemble",
            headers=t1_hdr,
            json={
                "subject_id": math["id"],
                "chapter_id": math_ch2["id"],
                "title": "T1 Set",
                "test_type": "weekly",
                "duration_minutes": 20,
                "easy_count": 1,
                "medium_count": 1,
                "hard_count": 1,
            },
        )
        assert r_t1_set.status_code == 201
        t1_set_id = r_t1_set.json()["id"]

        # Teacher 2 cannot inspect or close Teacher 1's set
        assert client.get(f"/api/v1/teacher/tests/{t1_set_id}", headers=t2_hdr).status_code == 403
        assert client.patch(f"/api/v1/teacher/tests/{t1_set_id}/status", headers=t2_hdr, json={"status": "closed"}).status_code == 403

    app.dependency_overrides.clear()
