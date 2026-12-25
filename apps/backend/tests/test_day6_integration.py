import uuid
from datetime import date, datetime, timedelta, timezone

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


def test_requested_analytics_edge_cases():
    settings = Settings(_env_file=None, min_attempts_for_classification=5)
    calc = RuleBasedMasteryCalculator(settings)
    rec = RuleBasedQuestionRecommender()
    base = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)

    # Zero attempts
    zero_m = calc.compute([])
    assert zero_m.attempted_count == 0
    assert zero_m.mastery_status == "insufficient_data"

    # All incorrect (5 misses)
    all_wrong = [
        {"is_correct": False, "difficulty": "easy", "time_taken_seconds": 15, "answered_at": base + timedelta(minutes=i)}
        for i in range(5)
    ]
    wrong_m = calc.compute(all_wrong)
    assert wrong_m.raw_accuracy_pct == 0.0
    assert wrong_m.mastery_status == "requires_attention"

    # Only subjective (ungraded)
    only_subj = [
        {"is_correct": None, "difficulty": "hard", "time_taken_seconds": 120, "answered_at": base + timedelta(minutes=i)}
        for i in range(6)
    ]
    assert calc.compute(only_subj).attempted_count == 0
    assert calc.compute(only_subj).mastery_status == "insufficient_data"

    # Sudden improvement vs sudden decline (improving must not be penalized on consistency)
    imp = [
        {"is_correct": c, "difficulty": "medium", "time_taken_seconds": 20, "answered_at": base + timedelta(minutes=i)}
        for i, c in enumerate([False, False, False, True, True, True])
    ]
    dec = [
        {"is_correct": c, "difficulty": "medium", "time_taken_seconds": 20, "answered_at": base + timedelta(minutes=i)}
        for i, c in enumerate([True, True, True, False, False, False])
    ]
    assert calc.compute(imp).consistency_pct == 100.0
    assert calc.compute(imp).mastery_score > calc.compute(dec).mastery_score

    # No alternative questions available (1-question pool) -> graceful empty fallback or non-crash
    only_q = uuid.uuid4()
    picks = rec.select_questions(
        [{"id": only_q, "difficulty": "easy", "question_type": "mcq"}],
        [{"question_id": only_q, "is_correct": False}],
        "requires_attention",
        limit=3,
    )
    assert picks == []


@pytest.fixture()
def journey_env():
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
    other_parent_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add_all(
            [
                User(id=admin_id, email="admin@perc.edu", full_name="Admin", role="admin"),
                User(id=other_parent_id, email="other.parent@perc.edu", full_name="Other Parent", role="parent"),
            ]
        )
        db.commit()

    with TestClient(app) as client:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        other_parent_hdr = {"Authorization": f"Bearer {_token(other_parent_id)}"}

        cls_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()["id"]
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls_id}", headers=admin_hdr)
        client.post(f"/api/v1/admin/syllabus/initialize-cbse-10-questions/{cls_id}", headers=admin_hdr)

        subjects = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjects if s["code"] == "MATH-10")
        math_ch = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()[0]
        math_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={math_ch['id']}", headers=admin_hdr).json()

        # Schedule upcoming exam in Academic Calendar
        client.post(
            "/api/v1/admin/calendar",
            headers=admin_hdr,
            json={
                "class_id": cls_id,
                "subject_id": math["id"],
                "event_type": "exam",
                "title": "Unit Test 1: Real Numbers",
                "event_date": str(date.today() + timedelta(days=3)),
            },
        )

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher@perc.edu", "full_name": "Ananya Sharma", "subject_expertise": ["Mathematics"]},
        ).json()
        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "aarav@perc.edu",
                "full_name": "Aarav Verma",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"]],
                "parent": {"email": "rajesh@perc.edu", "full_name": "Rajesh Verma", "phone": "+919876543210", "relationship": "father"},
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

        # Look up linked parent user_id from DB
        with SessionLocal() as db:
            parent_user = db.query(User).filter(User.email == "rajesh@perc.edu").one()
            linked_parent_id = parent_user.id

        # Add extra practice questions under Math Concept 1 (Fundamental Theorem of Arithmetic)
        c1_id = math_concepts[0]["id"]
        for i in range(18):
            client.post(
                "/api/v1/admin/questions",
                headers=admin_hdr,
                json={
                    "concept_id": c1_id,
                    "question_type": "mcq",
                    "difficulty": "easy" if i < 10 else "hard",
                    "prompt": f"Journey FTA practice {i + 1}",
                    "explanation": "Prime factorization steps.",
                    "marks": 1.0,
                    "options": [
                        {"option_label": "A", "option_text": "Correct", "is_correct": True, "order_index": 1},
                        {"option_label": "B", "option_text": "Incorrect", "is_correct": False, "order_index": 2},
                    ],
                },
            )

        yield {
            "client": client,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"},
            "parent_hdr": {"Authorization": f"Bearer {_token(linked_parent_id)}"},
            "other_parent_hdr": other_parent_hdr,
            "student_id": student["student_id"],
            "math": math,
            "math_ch": math_ch,
            "math_concepts": math_concepts,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_complete_end_to_end_student_teacher_parent_journey(journey_env):
    client = journey_env["client"]
    admin_hdr = journey_env["admin_hdr"]
    teacher_hdr = journey_env["teacher_hdr"]
    student_hdr = journey_env["student_hdr"]
    parent_hdr = journey_env["parent_hdr"]
    other_parent_hdr = journey_env["other_parent_hdr"]
    student_id = journey_env["student_id"]
    c1 = journey_env["math_concepts"][0]

    # 1. Student learns Concept 1
    assert client.get(f"/api/v1/student/concepts/{c1['id']}", headers=student_hdr).status_code == 200

    # 2. Student answers 5 questions in Concept 1 incorrectly -> weak concept + TeacherIntervention
    c1_questions = client.get(f"/api/v1/teacher/questions?concept_id={c1['id']}", headers=teacher_hdr).json()
    for q in c1_questions[:5]:
        if q["question_type"] == "mcq":
            wrong_opt = next(o for o in q["options"] if not o["is_correct"])
            payload = {"question_id": q["id"], "selected_option_id": wrong_opt["id"], "time_taken_seconds": 15}
        else:
            payload = {"question_id": q["id"], "answer_text": "999", "time_taken_seconds": 15}
        client.post("/api/v1/student/practice/submit", headers=student_hdr, json=payload)

    weak = client.get("/api/v1/student/analytics/weak-concepts", headers=student_hdr).json()
    assert len(weak["weak_concepts"]) == 1
    assert weak["weak_concepts"][0]["metrics"]["mastery_status"] == "requires_attention"

    # Teacher receives pending intervention alert
    interventions = client.get("/api/v1/teacher/interventions", headers=teacher_hdr).json()
    assert len(interventions) == 1
    assert interventions[0]["status"] == "pending_review"

    # Teacher approves intervention (auditable log + parent notification)
    rev_res = client.post(
        f"/api/v1/teacher/interventions/{interventions[0]['id']}/review",
        headers=teacher_hdr,
        json={"action": "approve", "recommended_action": "Complete 15 FTA easy/hard reinforcement items.", "notify_parent": True},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "approved"
    assert rev_res.json()["approved_at"] is not None

    # 3. Student completes targeted practice & answers 16 questions correctly -> mastery improves to strong!
    for q in c1_questions[5:21]:
        if q["question_type"] == "mcq":
            right_opt = next(o for o in q["options"] if o["is_correct"])
            payload = {"question_id": q["id"], "selected_option_id": right_opt["id"], "time_taken_seconds": 12}
        else:
            val = str(q["correct_answer"]["value"])
            payload = {"question_id": q["id"], "answer_text": val, "time_taken_seconds": 12}
        client.post("/api/v1/student/practice/submit", headers=student_hdr, json=payload)

    # Mastery improved & pending weak-concept revision closed automatically
    prog = client.get("/api/v1/student/analytics/progress", headers=student_hdr).json()
    c1_prog = next(item for item in prog["concept_mastery"] if item["concept_id"] == c1["id"])
    assert c1_prog["mastery_status"] == "strong"
    assert len(prog["pending_revisions"]) == 0
    assert len(prog["attempt_trend"]) >= 10

    # 4. Teacher sees student improvement, logs attendance, grades subjective test, and sends feedback
    t_stu_ana = client.get(f"/api/v1/teacher/analytics/students/{student_id}", headers=teacher_hdr).json()
    assert len(t_stu_ana["weak_concepts"]["weak_concepts"]) == 0

    att_res = client.post(
        "/api/v1/teacher/attendance",
        headers=teacher_hdr,
        json={
            "attendance_date": str(date.today()),
            "subject_id": journey_env["math"]["id"],
            "records": [{"student_id": student_id, "status": "present", "remarks": "Active in class"}],
        },
    )
    assert att_res.status_code == 201

    fb_res = client.post(
        "/api/v1/teacher/feedback",
        headers=teacher_hdr,
        json={
            "student_id": student_id,
            "concept_id": c1["id"],
            "category": "praise",
            "feedback_text": "Strong recovery on Fundamental Theorem of Arithmetic.",
            "requires_parent_visibility": True,
        },
    )
    assert fb_res.status_code == 201

    # 5. Admin triggers weekly report & exam reminders
    rep_res = client.post("/api/v1/admin/reports/generate-weekly", headers=admin_hdr)
    assert rep_res.status_code == 200
    assert rep_res.json()[0]["whatsapp_sim_status"] == "simulated_sent"

    rem_res = client.post("/api/v1/admin/automation/exam-reminders?days_ahead=7", headers=admin_hdr)
    assert rem_res.status_code == 200
    assert rem_res.json()["reminders_dispatched"] == 1

    # 6. Linked Parent sees progress, attendance, feedback, upcoming exam & weekly report
    p_prog = client.get(f"/api/v1/parent/children/{student_id}/progress", headers=parent_hdr)
    assert p_prog.status_code == 200
    p_body = p_prog.json()
    assert "Fundamental Theorem of Arithmetic" in p_body["strong_concepts"]
    assert len(p_body["teacher_feedback"]) >= 2  # approved intervention + praise feedback
    assert len(p_body["upcoming_examinations"]) == 1

    p_att = client.get(f"/api/v1/parent/children/{student_id}/attendance", headers=parent_hdr).json()
    assert p_att["attendance_pct"] == 100.0

    p_reports = client.get(f"/api/v1/parent/children/{student_id}/reports", headers=parent_hdr).json()
    assert len(p_reports) == 1
    assert p_reports[0]["whatsapp_sim_status"] == "simulated_sent"

    # Linked parent received WhatsApp simulation notification
    p_notifs = client.get("/api/v1/notifications", headers=parent_hdr).json()
    assert any(n["channel"] == "whatsapp_sim" for n in p_notifs)

    # Unlinked parent is strictly blocked (403)
    assert client.get(f"/api/v1/parent/children/{student_id}/progress", headers=other_parent_hdr).status_code == 403
    assert client.get(f"/api/v1/parent/children/{student_id}/attendance", headers=other_parent_hdr).status_code == 403
    assert client.get(f"/api/v1/parent/children/{student_id}/reports", headers=other_parent_hdr).status_code == 403
