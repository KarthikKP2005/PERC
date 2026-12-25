import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import (
    LearningMaterial,
    StudentChapterMastery,
    TestAttempt as AttemptModel,
    User,
)

TEST_JWT_SECRET = "test-super-secret-jwt-key-32-chars-minimum"


def _token(user_id: uuid.UUID) -> str:
    payload = {
        "sub": str(user_id),
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def phase15_env():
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
            chapter_mastery_passing_pct=80.0,
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_settings

    admin_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(User(id=admin_id, email="admin15@perc.edu", full_name="Admin 15", role="admin"))
        db.commit()

    with TestClient(app) as client:
        admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
        cls_id = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-27"},
        ).json()["id"]

        math_subj = client.post(
            "/api/v1/admin/subjects",
            headers=admin_hdr,
            json={"class_id": cls_id, "name": "Mathematics", "code": "MATH10"},
        ).json()
        sci_subj = client.post(
            "/api/v1/admin/subjects",
            headers=admin_hdr,
            json={"class_id": cls_id, "name": "Science", "code": "SCI10"},
        ).json()

        # Math Ch1, Ch2, Ch3
        m_ch1 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 1, "title": "Real Numbers", "is_published": True},
        ).json()
        m_ch2 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 2, "title": "Polynomials", "is_published": True},
        ).json()
        m_ch3 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 3, "title": "Linear Equations", "is_published": True},
        ).json()

        # Science Ch1, Ch2 (separate subject isolation)
        s_ch1 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": sci_subj["id"], "chapter_number": 1, "title": "Chemical Reactions", "is_published": True},
        ).json()
        s_ch2 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": sci_subj["id"], "chapter_number": 2, "title": "Acids and Bases", "is_published": True},
        ).json()

        m_con1 = client.post(
            "/api/v1/admin/concepts",
            headers=admin_hdr,
            json={"chapter_id": m_ch1["id"], "order_index": 1, "title": "FTA"},
        ).json()
        m_con2 = client.post(
            "/api/v1/admin/concepts",
            headers=admin_hdr,
            json={"chapter_id": m_ch2["id"], "order_index": 1, "title": "Zeroes of Polynomial"},
        ).json()
        s_con1 = client.post(
            "/api/v1/admin/concepts",
            headers=admin_hdr,
            json={"chapter_id": s_ch1["id"], "order_index": 1, "title": "Balancing Equations"},
        ).json()
        s_con2 = client.post(
            "/api/v1/admin/concepts",
            headers=admin_hdr,
            json={"chapter_id": s_ch2["id"], "order_index": 1, "title": "pH Scale"},
        ).json()

        with SessionLocal() as db:
            mat2 = LearningMaterial(
                chapter_id=uuid.UUID(m_ch2["id"]),
                concept_id=uuid.UUID(m_con2["id"]),
                uploaded_by=admin_id,
                title="Ch2 Notes",
                material_type="note",
                content_body="Polynomial notes",
                is_published=True,
            )
            db.add(mat2)
            db.commit()
            m_mat2_id = str(mat2.id)

        def _make_mcq(concept_id: str, idx: int, diff: str = "easy", marks: float = 1.0):
            return client.post(
                "/api/v1/admin/questions",
                headers=admin_hdr,
                json={
                    "concept_id": concept_id,
                    "question_type": "mcq",
                    "difficulty": diff,
                    "prompt": f"Question {idx} ({diff})?",
                    "explanation": f"Explanation {idx}",
                    "marks": marks,
                    "options": [
                        {"option_label": "A", "option_text": "Right", "is_correct": True, "order_index": 1},
                        {"option_label": "B", "option_text": "Wrong", "is_correct": False, "order_index": 2},
                    ],
                },
            ).json()

        m_q = [_make_mcq(m_con1["id"], i + 1, diff=("easy", "medium", "hard")[i % 3], marks=1.0) for i in range(6)]
        m_q_4m = _make_mcq(m_con1["id"], 99, diff="hard", marks=4.0)
        m2_q = [_make_mcq(m_con2["id"], 201, marks=2.0), _make_mcq(m_con2["id"], 202, marks=2.0)]
        s_q1 = _make_mcq(s_con1["id"], 301, marks=2.0)
        s_q2 = _make_mcq(s_con2["id"], 401, marks=2.0)

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher15@perc.edu", "full_name": "Teacher 15", "subject_expertise": ["Mathematics", "Science"]},
        ).json()
        stu = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "stu15@perc.edu",
                "full_name": "Student 15",
                "class_id": cls_id,
                "academic_year": "2026-27",
                "education_board": "CBSE",
                "subject_ids": [math_subj["id"], sci_subj["id"]],
                "parent": {"email": "parent15@perc.edu", "full_name": "Parent 15", "phone": "+919876543210", "relationship": "mother"},
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={"teacher_id": teacher["teacher_id"], "student_id": stu["student_id"], "subject_id": math_subj["id"], "academic_year": "2026-27"},
        )
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={"teacher_id": teacher["teacher_id"], "student_id": stu["student_id"], "subject_id": sci_subj["id"], "academic_year": "2026-27"},
        )
        with SessionLocal() as db:
            parent_user = db.query(User).filter(User.email == "parent15@perc.edu").first()
            parent_id = str(parent_user.id)

        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(stu['user_id']))}"},
            "parent_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(parent_id))}"},
            "student_id": stu["student_id"],
            "math_subj": math_subj,
            "sci_subj": sci_subj,
            "m_ch1": m_ch1,
            "m_ch2": m_ch2,
            "m_ch3": m_ch3,
            "s_ch1": s_ch1,
            "s_ch2": s_ch2,
            "m_con1": m_con1,
            "m_con2": m_con2,
            "m_mat2_id": m_mat2_id,
            "m_q": m_q,
            "m_q_4m": m_q_4m,
            "m2_q": m2_q,
            "s_q1": s_q1,
            "s_q2": s_q2,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _answer_payload(questions_out: list, wrong_ids: set[str]):
    answers = []
    for q in questions_out:
        if q["question_type"] == "mcq":
            opt = next(
                o for o in q["options"] if (o["option_label"] == ("B" if q["id"] in wrong_ids else "A"))
            )
            answers.append({"question_id": q["id"], "selected_option_id": opt["id"], "time_taken_seconds": 10})
        elif q["question_type"] == "subjective":
            answers.append({"question_id": q["id"], "answer_text": "Student subjective work", "time_taken_seconds": 30})
    return answers


def test_progression_gate_enforcement_thresholds_and_isolation(phase15_env):
    client: TestClient = phase15_env["client"]
    admin_hdr = phase15_env["admin_hdr"]
    teacher_hdr = phase15_env["teacher_hdr"]
    student_hdr = phase15_env["student_hdr"]
    parent_hdr = phase15_env["parent_hdr"]
    m_ch1, m_ch2, m_ch3 = phase15_env["m_ch1"], phase15_env["m_ch2"], phase15_env["m_ch3"]
    s_ch1, s_ch2 = phase15_env["s_ch1"], phase15_env["s_ch2"]

    # 1 & 2. All published chapters in enrolled subjects are unlocked (sequential lock removed)
    bundle = client.get("/api/v1/student/academic", headers=student_hdr).json()
    ch_map = {c["id"]: c for c in bundle["chapters"]}
    assert ch_map[m_ch1["id"]]["is_unlocked"] is True
    assert ch_map[m_ch1["id"]]["is_passed"] is False
    assert ch_map[m_ch2["id"]]["is_unlocked"] is True
    assert ch_map[m_ch3["id"]]["is_unlocked"] is True
    assert ch_map[s_ch1["id"]]["is_unlocked"] is True
    assert ch_map[s_ch2["id"]]["is_unlocked"] is True

    # Teacher publishes a Chapter 2 mastery test -> student can now access it directly without completing Ch1
    ch2_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch2["id"],
            "title": "Chapter 2 Mastery",
            "test_type": "chapter_mastery",
            "duration_minutes": 15,
            "questions": [
                {"question_id": phase15_env["m2_q"][0]["id"], "order_index": 1, "marks": 2.0},
                {"question_id": phase15_env["m2_q"][1]["id"], "order_index": 2, "marks": 2.0},
            ],
        },
    ).json()

    # 13, 14, 15. Direct API requests to Ch2 now succeed (sequential lock removed; enrollment/published RBAC preserved)
    assert client.get(f"/api/v1/student/chapters/{m_ch2['id']}", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/concepts/{phase15_env['m_con2']['id']}", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/materials/{phase15_env['m_mat2_id']}/access", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/practice/concepts/{phase15_env['m_con2']['id']}", headers=student_hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/student/practice/submit",
            headers=student_hdr,
            json={"question_id": phase15_env["m2_q"][0]["id"], "selected_option_id": phase15_env["m2_q"][0]["options"][0]["id"], "time_taken_seconds": 5},
        ).status_code
        == 201
    )
    assert client.post(f"/api/v1/student/chapters/{m_ch2['id']}/assessment/start", headers=student_hdr).status_code == 200
    assert client.post(f"/api/v1/student/tests/{ch2_test['id']}/start", headers=student_hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/student/doubts",
            headers=student_hdr,
            json={"concept_id": phase15_env["m_con2"]["id"], "doubt_text": "Open chapter doubt test"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/student/ai-doubt/sessions",
            headers=student_hdr,
            json={"subject_id": phase15_env["math_subj"]["id"], "chapter_id": m_ch2["id"], "concept_id": phase15_env["m_con2"]["id"]},
        ).status_code
        == 201
    )

    # 16. Students cannot manipulate mastery or unlock state directly
    assert client.post(f"/api/v1/student/chapters/{m_ch2['id']}/unlock", headers=student_hdr).status_code in (404, 405)
    assert client.patch("/api/v1/student/chapters/mastery", headers=student_hdr, json={"is_unlocked": True}).status_code in (404, 405)

    # 18 & 19. Historical/regular weekly test + Admin & Teacher academic endpoints still work cleanly
    legacy_weekly = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": None,
            "title": "General Weekly Quiz",
            "test_type": "weekly",
            "duration_minutes": 15,
            "questions": [{"question_id": phase15_env["m_q"][0]["id"], "order_index": 1, "marks": 1.0}],
        },
    )
    assert legacy_weekly.status_code == 201
    wk_start = client.post(f"/api/v1/student/tests/{legacy_weekly.json()['id']}/start", headers=student_hdr)
    assert wk_start.status_code == 200
    wk_sub = client.post(
        f"/api/v1/student/tests/attempts/{wk_start.json()['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(wk_start.json()["questions"], set())},
    )
    assert wk_sub.status_code == 200
    assert wk_sub.json()["is_chapter_mastery"] is False
    assert len(client.get("/api/v1/teacher/academic", headers=teacher_hdr).json()["chapters"]) == 5
    assert len(client.get("/api/v1/admin/chapters", headers=admin_hdr).json()) == 5

    # 3 & 6. Marks-based calculation + 79% failure does NOT unlock Ch2:
    # Build Ch1 mastery test worth 100 marks (21 + 79 -> getting 79 right = 79.0%)
    q_21 = phase15_env["m_q"][0]
    q_79 = phase15_env["m_q_4m"]
    ch1_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch1["id"],
            "title": "Chapter 1 Mastery Assessment",
            "test_type": "chapter_mastery",
            "duration_minutes": 20,
            "questions": [
                {"question_id": q_21["id"], "order_index": 1, "marks": 21.0},
                {"question_id": q_79["id"], "order_index": 2, "marks": 79.0},
            ],
        },
    ).json()

    st1 = client.post(f"/api/v1/student/tests/{ch1_test['id']}/start", headers=student_hdr).json()
    sub_79 = client.post(
        f"/api/v1/student/tests/attempts/{st1['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(st1["questions"], {q_21["id"]})},  # 79 / 100 = 79% (1 of 2 questions = 50% count, 79% marks!)
    ).json()
    assert sub_79["chapter_mastery_pct"] == 79.0
    assert sub_79["chapter_passed"] is False
    assert sub_79["next_chapter_unlocked"] is False

    # Parent progress must NOT report Ch1 completed after 79%; Ch2 remains accessible (sequential lock removed)
    assert client.get(f"/api/v1/student/chapters/{m_ch2['id']}", headers=student_hdr).status_code == 200
    p_prog = client.get(f"/api/v1/parent/children/{phase15_env['student_id']}/progress", headers=parent_hdr).json()
    assert p_prog["completed_chapters_count"] == 0

    # 4 & 6. Marks vs count test with exact 80%:
    # 1-mark wrong + 4-mark right = 4/5 = 80.0% PASS (even though 1/2 questions = 50% count!)
    ch1_exact80_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch1["id"],
            "title": "Chapter 1 Marks Weighting Test",
            "test_type": "chapter_mastery",
            "duration_minutes": 15,
            "questions": [
                {"question_id": q_21["id"], "order_index": 1, "marks": 1.0},
                {"question_id": q_79["id"], "order_index": 2, "marks": 4.0},
                {"question_id": phase15_env["s_q1"]["id"], "order_index": 3, "marks": 10.0, "question_role": "revision"},
            ],
        },
    ).json()
    # Wait: test creation checks all questions belong to math subject; let's verify revision question in test_questions belongs to math or allow cross-subject test creation only if same subject.
    # Since s_q1 is Science, create a Math Ch2 revision question OR check that creating with same-subject Ch2 revision question excludes it from Ch1 mastery!
    assert ch1_exact80_test.get("detail") == "All test questions must belong to the test subject."

    ch1_marks_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch1["id"],
            "title": "Chapter 1 Exact 80 Marks Test",
            "test_type": "chapter_mastery",
            "duration_minutes": 15,
            "questions": [
                {"question_id": q_21["id"], "order_index": 1, "marks": 1.0},
                {"question_id": q_79["id"], "order_index": 2, "marks": 4.0},
                {"question_id": phase15_env["m2_q"][0]["id"], "order_index": 3, "marks": 10.0, "question_role": "revision"},
            ],
        },
    ).json()
    st_80 = client.post(f"/api/v1/student/tests/{ch1_marks_test['id']}/start", headers=student_hdr).json()
    # First attempt on this test uses its configured questions; answer q_21 WRONG (0/1), q_79 RIGHT (4/4), revision WRONG (0/10)
    # Current-chapter mastery = 4/5 = 80.0% PASS regardless of revision question!
    sub_80 = client.post(
        f"/api/v1/student/tests/attempts/{st_80['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(st_80["questions"], {q_21["id"], phase15_env["m2_q"][0]["id"]})},
    ).json()
    assert sub_80["chapter_mastery_pct"] == 80.0
    assert sub_80["chapter_passed"] is True
    assert sub_80["next_chapter_unlocked"] is True
    assert sub_80["next_chapter_id"] == m_ch2["id"]
    assert sub_80["revision_max_score"] == 10.0
    assert sub_80["revision_score"] == 0.0

    # All published chapters remain accessible without sequential lock
    assert client.get(f"/api/v1/student/chapters/{m_ch2['id']}", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/chapters/{m_ch3['id']}", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/chapters/{s_ch2['id']}", headers=student_hdr).status_code == 200

    # Parent progress reports 1 passed chapter (Math Ch1)
    p_prog_after = client.get(f"/api/v1/parent/children/{phase15_env['student_id']}/progress", headers=parent_hdr).json()
    assert p_prog_after["completed_chapters_count"] == 1

    # 7. A subsequent failed attempt does NOT erase previous attempts or best score/pass state
    assert client.get(f"/api/v1/student/tests/attempts/{sub_79['attempt_id']}", headers=student_hdr).status_code == 200
    assert client.get(f"/api/v1/student/tests/attempts/{sub_80['attempt_id']}", headers=student_hdr).status_code == 200


def test_retake_question_selection_pool_fallback_and_subjective_grading(phase15_env):
    client: TestClient = phase15_env["client"]
    SessionLocal = phase15_env["SessionLocal"]
    admin_hdr = phase15_env["admin_hdr"]
    teacher_hdr = phase15_env["teacher_hdr"]
    student_hdr = phase15_env["student_hdr"]
    m_ch1, m_ch2 = phase15_env["m_ch1"], phase15_env["m_ch2"]
    m_con1 = phase15_env["m_con1"]
    m_q = phase15_env["m_q"]

    # Create a 3-question teacher chapter_mastery test on Ch1 (out of 7+ active Ch1 questions)
    ch1_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch1["id"],
            "title": "Ch1 Retake Bank Test",
            "test_type": "chapter_mastery",
            "duration_minutes": 15,
            "questions": [
                {"question_id": m_q[0]["id"], "order_index": 1, "marks": 1.0},
                {"question_id": m_q[1]["id"], "order_index": 2, "marks": 1.0},
                {"question_id": m_q[2]["id"], "order_index": 3, "marks": 1.0},
            ],
        },
    ).json()

    # 8. Attempt 1 fails (0/3 = 0%)
    a1 = client.post(f"/api/v1/student/tests/{ch1_test['id']}/start", headers=student_hdr).json()
    a1_ids = {q["id"] for q in a1["questions"]}
    assert len(a1_ids) == 3
    sub1 = client.post(
        f"/api/v1/student/tests/attempts/{a1['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(a1["questions"], a1_ids)},
    ).json()
    assert sub1["chapter_mastery_pct"] == 0.0
    assert sub1["chapter_passed"] is False

    # 9. Attempt 2 retake selects DIFFERENT / previously unseen questions from Ch1 bank
    a2 = client.post(f"/api/v1/student/tests/{ch1_test['id']}/start", headers=student_hdr).json()
    a2_ids = {q["id"] for q in a2["questions"]}
    assert len(a2_ids) == 3
    assert a1_ids.isdisjoint(a2_ids)  # zero overlap when enough unseen questions exist

    # Fail Attempt 2 as well (<80% marks)
    first_q = a2["questions"][0]
    total_a2_marks = sum(q["marks"] for q in a2["questions"])
    expected_sub2_pct = round((first_q["marks"] / total_a2_marks) * 100.0, 2)
    assert expected_sub2_pct < 80.0
    sub2 = client.post(
        f"/api/v1/student/tests/attempts/{a2['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(a2["questions"], a2_ids - {first_q["id"]})},
    ).json()
    assert sub2["chapter_mastery_pct"] == expected_sub2_pct
    assert sub2["chapter_passed"] is False

    # 10. Attempt 3 when unseen pool (<3 remaining unseen) is exhausted still succeeds cleanly!
    a3 = client.post(f"/api/v1/student/tests/{ch1_test['id']}/start", headers=student_hdr).json()
    assert len(a3["questions"]) == 3
    # Score 100% (>80% -> 5.) -> unlocks Ch2; historical failed attempts preserved
    sub3 = client.post(
        f"/api/v1/student/tests/attempts/{a3['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(a3["questions"], set())},
    ).json()
    assert sub3["chapter_mastery_pct"] == 100.0
    assert sub3["chapter_passed"] is True
    assert sub3["next_chapter_unlocked"] is True

    with SessionLocal() as db:
        scm = db.scalar(
            select(StudentChapterMastery).where(
                StudentChapterMastery.student_id == uuid.UUID(phase15_env["student_id"]),
                StudentChapterMastery.chapter_id == uuid.UUID(m_ch1["id"]),
            )
        )
        assert scm is not None
        assert scm.total_attempts == 3
        assert float(scm.best_mastery_pct) == 100.0
        assert scm.is_passed is True
        all_att = db.scalars(
            select(AttemptModel).where(
                AttemptModel.student_id == uuid.UUID(phase15_env["student_id"]),
                AttemptModel.chapter_id == uuid.UUID(m_ch1["id"]),
            )
        ).all()
        assert len(all_att) == 3

    # 11 & 12. Subjective questions in Ch2 mastery assessment do NOT unlock Ch3 until teacher grading finishes!
    subj_q = client.post(
        "/api/v1/admin/questions",
        headers=admin_hdr,
        json={
            "concept_id": phase15_env["m_con2"]["id"],
            "question_type": "subjective",
            "difficulty": "medium",
            "prompt": "Prove factor theorem for p(a) = 0.",
            "correct_answer": {"rubric": "Division algorithm proof"},
            "marks": 8.0,
        },
    ).json()

    ch2_subj_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": phase15_env["math_subj"]["id"],
            "chapter_id": m_ch2["id"],
            "title": "Ch2 Subjective Mastery",
            "test_type": "chapter_mastery",
            "duration_minutes": 25,
            "questions": [
                {"question_id": phase15_env["m2_q"][0]["id"], "order_index": 1, "marks": 2.0},
                {"question_id": subj_q["id"], "order_index": 2, "marks": 8.0},
            ],
        },
    ).json()

    s2_start = client.post(f"/api/v1/student/tests/{ch2_subj_test['id']}/start", headers=student_hdr).json()
    # Student answers the 2-mark MCQ correctly, plus subjective awaiting review
    s2_sub = client.post(
        f"/api/v1/student/tests/attempts/{s2_start['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_payload(s2_start["questions"], set())},
    ).json()
    assert s2_sub["status"] == "pending_review"
    assert s2_sub["chapter_mastery_pct"] is None
    assert s2_sub["chapter_passed"] is None
    assert s2_sub["next_chapter_unlocked"] is False
    # Ch3 remains accessible (sequential lock removed), while mastery grading stays pending_review
    assert client.get(f"/api/v1/student/chapters/{phase15_env['m_ch3']['id']}", headers=student_hdr).status_code == 200

    # 12. Teacher grades subjective question 7/8 -> total 9/10 = 90% PASS -> unlocks Ch3!
    graded = client.post(
        f"/api/v1/teacher/attempts/{s2_start['attempt_id']}/evaluate",
        headers=teacher_hdr,
        json={
            "grades": [
                {
                    "question_id": subj_q["id"],
                    "marks_awarded": 7.0,
                    "is_correct": True,
                    "feedback_note": "Clear derivation.",
                }
            ]
        },
    ).json()
    assert graded["status"] == "evaluated"
    assert graded["chapter_mastery_pct"] == 90.0
    assert graded["chapter_passed"] is True
    assert graded["next_chapter_unlocked"] is True
    assert client.get(f"/api/v1/student/chapters/{phase15_env['m_ch3']['id']}", headers=student_hdr).status_code == 200
