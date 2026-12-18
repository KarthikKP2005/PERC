import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.analytics.engine import RuleBasedMasteryCalculator
from app.analytics.recommender import RuleBasedQuestionRecommender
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


def test_multifactor_mastery_calculator_edges():
    settings = Settings(_env_file=None, min_attempts_for_classification=5)
    calc = RuleBasedMasteryCalculator(settings)
    base_time = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)

    # 1. Insufficient data guard even with 100% on 3 attempts
    few = [
        {"is_correct": True, "difficulty": "hard", "time_taken_seconds": 20, "answered_at": base_time + timedelta(minutes=i)}
        for i in range(3)
    ]
    few_m = calc.compute(few)
    assert few_m.is_sufficient_data is False
    assert few_m.mastery_status == "insufficient_data"

    # 2. Ungraded subjective (is_correct=None) must be ignored completely
    with_subj = few + [{"is_correct": None, "difficulty": "hard", "time_taken_seconds": 60, "answered_at": base_time + timedelta(minutes=4)}]
    assert calc.compute(with_subj).attempted_count == 3

    # 3. Recency & consistency: improving vs collapsing vs oscillating (all 50% raw accuracy)
    improving = [
        {"is_correct": c, "difficulty": "medium", "time_taken_seconds": 25, "answered_at": base_time + timedelta(minutes=i)}
        for i, c in enumerate([False, False, False, True, True, True])
    ]
    collapsing = [
        {"is_correct": c, "difficulty": "medium", "time_taken_seconds": 25, "answered_at": base_time + timedelta(minutes=i)}
        for i, c in enumerate([True, True, True, False, False, False])
    ]
    oscillating = [
        {"is_correct": c, "difficulty": "medium", "time_taken_seconds": 25, "answered_at": base_time + timedelta(minutes=i)}
        for i, c in enumerate([True, False, True, False, True, False])
    ]
    imp_m = calc.compute(improving)
    col_m = calc.compute(collapsing)
    osc_m = calc.compute(oscillating)
    assert imp_m.raw_accuracy_pct == col_m.raw_accuracy_pct == osc_m.raw_accuracy_pct == 50.0
    assert imp_m.recent_accuracy_pct > col_m.recent_accuracy_pct
    assert imp_m.mastery_score > col_m.mastery_score
    assert imp_m.consistency_pct > osc_m.consistency_pct

    # 4. Difficulty weighting: hard correct > easy correct when mixed with misses
    hard_wins = [
        {"is_correct": True, "difficulty": "hard", "time_taken_seconds": 20, "answered_at": base_time + timedelta(minutes=i)}
        for i in range(3)
    ] + [
        {"is_correct": False, "difficulty": "easy", "time_taken_seconds": 20, "answered_at": base_time + timedelta(minutes=3 + i)}
        for i in range(2)
    ]
    easy_wins = [
        {"is_correct": True, "difficulty": "easy", "time_taken_seconds": 20, "answered_at": base_time + timedelta(minutes=i)}
        for i in range(3)
    ] + [
        {"is_correct": False, "difficulty": "hard", "time_taken_seconds": 20, "answered_at": base_time + timedelta(minutes=3 + i)}
        for i in range(2)
    ]
    assert calc.compute(hard_wins).difficulty_weighted_pct > calc.compute(easy_wins).difficulty_weighted_pct


def test_recommender_diversity_non_repetition_and_mastered_exclusion():
    rec = RuleBasedQuestionRecommender()
    q1, q2, q3, q4, q5 = [uuid.uuid4() for _ in range(5)]
    candidates = [
        {"id": q1, "difficulty": "easy", "question_type": "mcq"},
        {"id": q2, "difficulty": "easy", "question_type": "numerical"},
        {"id": q3, "difficulty": "medium", "question_type": "mcq"},
        {"id": q4, "difficulty": "hard", "question_type": "numerical"},
        {"id": q5, "difficulty": "easy", "question_type": "mcq"},
    ]
    # Never recommend for strong or insufficient_data
    assert rec.select_questions(candidates, [], "strong") == []
    assert rec.select_questions(candidates, [], "insufficient_data") == []

    # Avoid repeating already answered q1 and prioritize unseen easy/diverse types
    history = [{"question_id": q1, "is_correct": False}]
    picks = rec.select_questions(candidates, history, "requires_attention", limit=3)
    assert q1 not in picks
    assert q2 in picks and q5 in picks
    assert len(picks) == 3


@pytest.fixture()
def analytics_env():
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
            min_attempts_for_classification=5,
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
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)

        subjects = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjects if s["code"] == "MATH-10")
        science = next(s for s in subjects if s["code"] == "SCI-10")
        math_ch = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()[0]
        math_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={math_ch['id']}", headers=admin_hdr).json()

        teacher_a = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "ta@perc.edu", "full_name": "Teacher A", "subject_expertise": ["Mathematics"]},
        ).json()
        teacher_b = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "tb@perc.edu", "full_name": "Teacher B", "subject_expertise": ["Science"]},
        ).json()
        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "student@perc.edu",
                "full_name": "Aarav",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"], science["id"]],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": teacher_a["teacher_id"],
                "student_id": student["student_id"],
                "subject_id": math["id"],
                "academic_year": "2026-2027",
            },
        )

        # Add extra easy/medium questions under Math Concept 1 so we have 5+ distinct questions
        c1_id = math_concepts[0]["id"]
        for i in range(4):
            client.post(
                "/api/v1/admin/questions",
                headers=admin_hdr,
                json={
                    "concept_id": c1_id,
                    "question_type": "numerical" if i % 2 == 0 else "mcq",
                    "difficulty": "easy",
                    "prompt": f"Extra FTA practice question {i + 1}",
                    "correct_answer": {"value": 10 + i} if i % 2 == 0 else {},
                    "explanation": "Prime factorization explanation.",
                    "marks": 1.0,
                    "options": (
                        [
                            {"option_label": "A", "option_text": "Right", "is_correct": True, "order_index": 1},
                            {"option_label": "B", "option_text": "Wrong", "is_correct": False, "order_index": 2},
                        ]
                        if i % 2 != 0
                        else []
                    ),
                },
            )

        yield {
            "client": client,
            "class_id": cls_id,
            "admin_hdr": admin_hdr,
            "ta_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher_a['user_id']))}"},
            "tb_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher_b['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"},
            "student_id": student["student_id"],
            "math": math,
            "math_ch": math_ch,
            "math_concepts": math_concepts,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_end_to_end_weak_concept_lifecycle_and_role_isolation(analytics_env):
    client = analytics_env["client"]
    admin_hdr = analytics_env["admin_hdr"]
    ta_hdr = analytics_env["ta_hdr"]
    tb_hdr = analytics_env["tb_hdr"]
    student_hdr = analytics_env["student_hdr"]
    student_id = analytics_env["student_id"]
    c1 = analytics_env["math_concepts"][0]
    c2 = analytics_env["math_concepts"][1]
    c3 = analytics_env["math_concepts"][2]

    # 1. Ungraded subjective answer in weekly test must NOT affect concept mastery
    c3_questions = client.get(f"/api/v1/teacher/questions?concept_id={c3['id']}", headers=ta_hdr).json()
    subj_q = next(q for q in c3_questions if q["question_type"] == "subjective")
    test = client.post(
        "/api/v1/teacher/tests",
        headers=ta_hdr,
        json={
            "subject_id": analytics_env["math"]["id"],
            "chapter_id": analytics_env["math_ch"]["id"],
            "title": "Irrational Subjective Check",
            "duration_minutes": 15,
            "status": "published",
            "questions": [{"question_id": subj_q["id"], "order_index": 1, "marks": 3.0}],
        },
    ).json()
    att = client.post(f"/api/v1/student/tests/{test['id']}/start", headers=student_hdr).json()
    client.post(
        f"/api/v1/student/tests/attempts/{att['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": [{"question_id": subj_q["id"], "answer_text": "My proof", "time_taken_seconds": 40}]},
    )
    prog_before = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    c3_perf = next(item for item in prog_before["concept_mastery"] if item["concept_id"] == c3["id"])
    assert c3_perf["attempted_count"] == 0
    assert c3_perf["mastery_status"] == "insufficient_data"

    # 2. Teacher marks Concept 2 taught -> teaching_completion_pct increases, student_mastery_pct remains 0%
    client.post(
        f"/api/v1/teacher/concepts/{c2['id']}/teaching-status",
        headers=ta_hdr,
        json={"class_id": analytics_env["class_id"], "is_completed": True},
    )
    prog_taught = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    math_ch_prog = next(ch for ch in prog_taught["chapter_progress"] if ch["chapter_id"] == analytics_env["math_ch"]["id"])
    assert math_ch_prog["teaching_completed_concepts"] == 1
    assert math_ch_prog["teaching_completion_pct"] > 0
    assert math_ch_prog["student_mastery_pct"] == 0.0

    # 3. Student answers 5 questions in Concept 1 incorrectly -> triggers requires_attention + RevisionSchedule
    c1_questions = client.get(f"/api/v1/teacher/questions?concept_id={c1['id']}", headers=ta_hdr).json()
    assert len(c1_questions) >= 6
    for q in c1_questions[:5]:
        if q["question_type"] == "mcq":
            wrong_opt = next(o for o in q["options"] if not o["is_correct"])
            payload = {"question_id": q["id"], "selected_option_id": wrong_opt["id"], "time_taken_seconds": 20}
        else:
            payload = {"question_id": q["id"], "answer_text": "9999", "time_taken_seconds": 25}
        client.post("/api/v1/student/practice/submit", headers=student_hdr, json=payload)

    weak_res = client.get("/api/v1/student/analytics/weak-concepts", headers=student_hdr)
    assert weak_res.status_code == 200
    weak_body = weak_res.json()
    assert len(weak_body["weak_concepts"]) == 1
    wc = weak_body["weak_concepts"][0]
    assert wc["concept_id"] == c1["id"]
    assert wc["metrics"]["mastery_status"] == "requires_attention"
    assert len(wc["incorrect_questions"]) == 5
    assert len(wc["recommended_questions"]) >= 1
    # Ensure previously answered questions are not immediately recommended when unseen ones exist
    answered_first_5 = {q["id"] for q in c1_questions[:5]}
    rec_ids = {r["id"] for r in wc["recommended_questions"]}
    assert not rec_ids.issubset(answered_first_5)

    # 4. Role isolation checks
    assert client.get(f"/api/v1/teacher/analytics/students/{student_id}", headers=ta_hdr).status_code == 200
    assert client.get(f"/api/v1/teacher/analytics/students/{student_id}", headers=tb_hdr).status_code == 403
    assert client.get("/api/v1/admin/analytics/overview", headers=student_hdr).status_code == 403

    admin_ana = client.get("/api/v1/admin/analytics/overview", headers=admin_hdr).json()
    assert len(admin_ana["students_requiring_attention"]) == 1
    assert admin_ana["students_requiring_attention"][0]["student_id"] == student_id

    # 5. Student completes scheduled revision
    prog_with_rev = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    assert len(prog_with_rev["pending_revisions"]) == 1
    rev_id = prog_with_rev["pending_revisions"][0]["id"]
    done_rev = client.post(f"/api/v1/student/revisions/{rev_id}/complete", headers=student_hdr)
    assert done_rev.status_code == 200
    assert done_rev.json()["status"] == "completed"
