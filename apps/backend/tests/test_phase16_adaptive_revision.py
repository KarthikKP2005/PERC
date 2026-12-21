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
    ConceptPerformance,
    Question,
    StudentChapterMastery,
    StudentQuestionExposure,
    User,
)
from app.services.chapter_mastery_service import (
    compute_80_20_allocation,
    select_cumulative_revision_candidates,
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
def phase16_env():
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
        db.add(User(id=admin_id, email="admin16@perc.edu", full_name="Admin 16", role="admin"))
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
        arch_subj = client.post(
            "/api/v1/admin/subjects",
            headers=admin_hdr,
            json={"class_id": cls_id, "name": "Archived History", "code": "HIS10"},
        ).json()

        ch1 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 1, "title": "Ch1 Real Numbers", "is_published": True},
        ).json()
        ch2 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 2, "title": "Ch2 Polynomials", "is_published": True},
        ).json()
        ch3 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 3, "title": "Ch3 Linear Eqs", "is_published": True},
        ).json()
        ch4_locked = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": math_subj["id"], "chapter_number": 4, "title": "Ch4 Quadratics", "is_published": True},
        ).json()
        sci_ch1 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": sci_subj["id"], "chapter_number": 1, "title": "Sci Ch1", "is_published": True},
        ).json()
        arch_ch1 = client.post(
            "/api/v1/admin/chapters",
            headers=admin_hdr,
            json={"subject_id": arch_subj["id"], "chapter_number": 1, "title": "Arch Ch1", "is_published": True},
        ).json()

        c1_a = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": ch1["id"], "order_index": 1, "title": "Euclid Lemma Extra"}).json()
        c1_b = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": ch1["id"], "order_index": 2, "title": "Prime Factors"}).json()
        c2 = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": ch2["id"], "order_index": 1, "title": "Polynomial Zeroes"}).json()
        c3 = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": ch3["id"], "order_index": 1, "title": "Pair of Lines"}).json()
        c4 = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": ch4_locked["id"], "order_index": 1, "title": "Roots"}).json()
        s_c1 = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": sci_ch1["id"], "order_index": 1, "title": "Reactions"}).json()
        a_c1 = client.post("/api/v1/admin/concepts", headers=admin_hdr, json={"chapter_id": arch_ch1["id"], "order_index": 1, "title": "Ancient"}).json()

        def _q(concept_id: str, idx: int, marks: float = 1.0, diff: str = "medium"):
            res = client.post(
                "/api/v1/admin/questions",
                headers=admin_hdr,
                json={
                    "concept_id": concept_id,
                    "question_type": "mcq",
                    "difficulty": diff,
                    "prompt": f"Question {idx}?",
                    "explanation": f"Exp {idx}",
                    "marks": marks,
                    "options": [
                        {"option_label": "A", "option_text": "Correct", "is_correct": True, "order_index": 1},
                        {"option_label": "B", "option_text": "Wrong", "is_correct": False, "order_index": 2},
                    ],
                },
            )
            assert res.status_code == 201, res.text
            return res.json()

        # 5 questions in Ch1 (split across c1_a and c1_b), 10 in Ch2, 10 in Ch3, 2 in locked Ch4, 2 in Sci, 2 in Archived
        q_ch1_a = [_q(c1_a["id"], i, diff=("easy", "medium", "hard")[i % 3]) for i in range(1, 4)]
        q_ch1_b = [_q(c1_b["id"], i, diff="medium") for i in range(4, 7)]
        q_ch1_arch = _q(c1_a["id"], 999)
        assert client.post(f"/api/v1/admin/questions/{q_ch1_arch['id']}/archive", headers=admin_hdr).status_code == 200

        q_ch2 = [_q(c2["id"], 100 + i, diff=("easy", "medium", "hard")[i % 3]) for i in range(1, 11)]
        q_ch3 = [_q(c3["id"], 200 + i, diff=("easy", "medium", "hard")[i % 3]) for i in range(1, 11)]
        q_ch4 = [_q(c4["id"], 300 + i) for i in range(1, 3)]
        q_sci = [_q(s_c1["id"], 400 + i) for i in range(1, 3)]
        q_arch_subj = [_q(a_c1["id"], 500 + i) for i in range(1, 3)]

        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "teacher16@perc.edu", "full_name": "Teacher 16", "subject_expertise": ["Mathematics", "Science"]},
        ).json()
        stu = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "stu16@perc.edu",
                "full_name": "Student 16",
                "class_id": cls_id,
                "academic_year": "2026-27",
                "education_board": "CBSE",
                "subject_ids": [math_subj["id"], sci_subj["id"], arch_subj["id"]],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={"teacher_id": teacher["teacher_id"], "student_id": stu["student_id"], "subject_id": math_subj["id"], "academic_year": "2026-27"},
        )
        # Archive arch_subj AFTER creation to verify exclusion from adaptive revision
        assert client.post(f"/api/v1/admin/subjects/{arch_subj['id']}/archive", headers=admin_hdr).status_code == 200

        yield {
            "client": client,
            "SessionLocal": SessionLocal,
            "admin_hdr": admin_hdr,
            "teacher_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"},
            "student_hdr": {"Authorization": f"Bearer {_token(uuid.UUID(stu['user_id']))}"},
            "student_id": stu["student_id"],
            "math_subj": math_subj,
            "sci_subj": sci_subj,
            "ch1": ch1,
            "ch2": ch2,
            "ch3": ch3,
            "ch4_locked": ch4_locked,
            "c1_a": c1_a,
            "c1_b": c1_b,
            "c2": c2,
            "q_ch1_a": q_ch1_a,
            "q_ch1_b": q_ch1_b,
            "q_ch1_arch": q_ch1_arch,
            "q_ch2": q_ch2,
            "q_ch3": q_ch3,
            "q_ch4": q_ch4,
            "q_sci": q_sci,
            "q_arch_subj": q_arch_subj,
        }

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _answer_all(questions_out: list, wrong_ids: set[str]):
    return [
        {
            "question_id": q["id"],
            "selected_option_id": next(
                o["id"] for o in q["options"] if o["option_label"] == ("B" if q["id"] in wrong_ids else "A")
            ),
            "time_taken_seconds": 8,
        }
        for q in questions_out
    ]


def test_80_20_composition_exposure_isolation_and_mastery_gate(phase16_env):
    client: TestClient = phase16_env["client"]
    SessionLocal = phase16_env["SessionLocal"]
    admin_hdr = phase16_env["admin_hdr"]
    teacher_hdr = phase16_env["teacher_hdr"]
    student_hdr = phase16_env["student_hdr"]
    math_subj = phase16_env["math_subj"]
    ch1, ch2, ch3, ch4_locked = phase16_env["ch1"], phase16_env["ch2"], phase16_env["ch3"], phase16_env["ch4_locked"]
    ch1_all_q_ids = {q["id"] for q in (phase16_env["q_ch1_a"] + phase16_env["q_ch1_b"])}
    ch2_all_q_ids = {q["id"] for q in phase16_env["q_ch2"]}
    ch3_all_q_ids = {q["id"] for q in phase16_env["q_ch3"]}
    ch4_q_ids = {q["id"] for q in phase16_env["q_ch4"]}
    sci_q_ids = {q["id"] for q in phase16_env["q_sci"]}
    arch_subj_q_ids = {q["id"] for q in phase16_env["q_arch_subj"]}
    arch_q_id = phase16_env["q_ch1_arch"]["id"]

    # 15. Sensible rounding on small and larger assessments
    assert compute_80_20_allocation(5, False) == (5, 0)
    assert compute_80_20_allocation(5, True) == (4, 1)
    assert compute_80_20_allocation(10, True) == (8, 2)
    assert compute_80_20_allocation(15, True) == (12, 3)
    assert compute_80_20_allocation(20, True) == (16, 4)

    # Admin & Teacher browsing question bank MUST NOT increment exposure counts (12)
    assert client.get(f"/api/v1/admin/questions?chapter_id={ch1['id']}", headers=admin_hdr).status_code == 200
    assert client.get(f"/api/v1/teacher/questions?subject_id={math_subj['id']}", headers=teacher_hdr).status_code == 200
    with SessionLocal() as db:
        assert len(db.scalars(select(StudentQuestionExposure)).all()) == 0

    # 1 & 12 & 13. Chapter 1 assessment has 100% Ch1 questions (0 revision)
    ch1_start = client.post(f"/api/v1/student/chapters/{ch1['id']}/assessment/start", headers=student_hdr).json()
    assert ch1_start["current_chapter_question_count"] == len(ch1_start["questions"])
    assert ch1_start["revision_question_count"] == 0
    assert {q["id"] for q in ch1_start["questions"]}.issubset(ch1_all_q_ids)

    # Resuming the same in-progress attempt MUST NOT double-count exposures (13)
    ch1_resume = client.post(f"/api/v1/student/chapters/{ch1['id']}/assessment/start", headers=student_hdr).json()
    assert ch1_resume["attempt_id"] == ch1_start["attempt_id"]
    with SessionLocal() as db:
        exps = db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == uuid.UUID(phase16_env["student_id"])
            )
        ).all()
        assert len(exps) == len(ch1_start["questions"])
        assert all(int(e.exposure_count) == 1 for e in exps)

    # Pass Ch1 cleanly (100%) -> unlocks Ch2; submission updates correctness WITHOUT inflating exposure_count!
    ch1_sub = client.post(
        f"/api/v1/student/tests/attempts/{ch1_start['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_all(ch1_start["questions"], set())},
    ).json()
    assert ch1_sub["chapter_mastery_pct"] == 100.0
    assert ch1_sub["next_chapter_unlocked"] is True
    with SessionLocal() as db:
        exps_after = db.scalars(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == uuid.UUID(phase16_env["student_id"])
            )
        ).all()
        assert all(int(e.exposure_count) == 1 for e in exps_after)
        assert all(e.last_is_correct is True and e.total_correct_attempts == 1 for e in exps_after)

    # 2, 4, 5, 6, 7, 16. Chapter 2 targets 80/20 composition (8 current Ch2 + 2 revision from Ch1)
    ch2_start = client.post(f"/api/v1/student/chapters/{ch2['id']}/assessment/start", headers=student_hdr).json()
    assert ch2_start["current_chapter_question_count"] == 8
    assert ch2_start["revision_question_count"] == 2
    assert len(ch2_start["questions"]) == 10
    ch2_started_qids = [q["id"] for q in ch2_start["questions"]]
    assert len(ch2_started_qids) == len(set(ch2_started_qids))  # no duplicate question
    assert arch_q_id not in ch2_started_qids
    assert ch4_q_ids.isdisjoint(ch2_started_qids)
    assert sci_q_ids.isdisjoint(ch2_started_qids)
    assert arch_subj_q_ids.isdisjoint(ch2_started_qids)

    # 17, 18, 19. Good revision performance CANNOT compensate for <80% current-chapter failure!
    # Answer 2 revision questions RIGHT (2/2 = 100%), and answer 2 of 8 current Ch2 questions WRONG (6/8 = 75% < 80%)
    # Overall raw score = 8/10 = 80%, yet current-chapter mastery = 75.0% -> MUST NOT unlock Ch3!
    cur_ch2_qids = [q["id"] for q in ch2_start["questions"] if q["id"] in ch2_all_q_ids]
    wrong_2 = set(cur_ch2_qids[:2])
    ch2_fail = client.post(
        f"/api/v1/student/tests/attempts/{ch2_start['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_all(ch2_start["questions"], wrong_2)},
    ).json()
    assert ch2_fail["total_score"] == 8.0
    assert ch2_fail["max_score"] == 10.0
    assert ch2_fail["current_chapter_score"] == 6.0
    assert ch2_fail["current_chapter_max_score"] == 8.0
    assert ch2_fail["revision_score"] == 2.0
    assert ch2_fail["revision_max_score"] == 2.0
    assert ch2_fail["chapter_mastery_pct"] == 75.0
    assert ch2_fail["chapter_passed"] is False
    assert ch2_fail["next_chapter_unlocked"] is False
    assert client.get(f"/api/v1/student/chapters/{ch3['id']}", headers=student_hdr).status_code == 403

    # 20 & 24. Retake Ch2, score 100% on current Ch2 questions (even if missing a revision question) -> unlocks Ch3!
    ch2_retake = client.post(f"/api/v1/student/chapters/{ch2['id']}/assessment/start", headers=student_hdr).json()
    assert ch2_retake["current_chapter_question_count"] == 8
    assert ch2_retake["revision_question_count"] == 2
    rev_qids_retake = {q["id"] for q in ch2_retake["questions"] if q["id"] in ch1_all_q_ids}
    ch2_pass = client.post(
        f"/api/v1/student/tests/attempts/{ch2_retake['attempt_id']}/submit",
        headers=student_hdr,
        json={"answers": _answer_all(ch2_retake["questions"], rev_qids_retake)},
    ).json()
    assert ch2_pass["current_chapter_score"] == 8.0
    assert ch2_pass["revision_score"] == 0.0
    assert ch2_pass["chapter_mastery_pct"] == 100.0
    assert ch2_pass["chapter_passed"] is True
    assert ch2_pass["next_chapter_unlocked"] is True
    assert client.get(f"/api/v1/student/chapters/{ch3['id']}", headers=student_hdr).status_code == 200

    # 3 & 14. Chapter 3 selects revision questions from earlier passed chapters (Ch1 & Ch2), NEVER locked Ch4
    ch3_start = client.post(f"/api/v1/student/chapters/{ch3['id']}/assessment/start", headers=student_hdr).json()
    assert ch3_start["current_chapter_question_count"] == 8
    assert ch3_start["revision_question_count"] == 2
    ch3_rev_ids = {q["id"] for q in ch3_start["questions"] if q["id"] not in ch3_all_q_ids}
    assert len(ch3_rev_ids) == 2
    assert ch3_rev_ids.issubset(ch1_all_q_ids | ch2_all_q_ids)
    assert ch4_q_ids.isdisjoint({q["id"] for q in ch3_start["questions"]})

    # 22. Existing regular weekly tests remain unaffected (100% teacher questions)
    wk_test = client.post(
        "/api/v1/teacher/tests",
        headers=teacher_hdr,
        json={
            "subject_id": math_subj["id"],
            "chapter_id": ch2["id"],
            "title": "Regular Weekly Check",
            "test_type": "weekly",
            "duration_minutes": 15,
            "questions": [
                {"question_id": phase16_env["q_ch2"][0]["id"], "order_index": 1, "marks": 1.0},
                {"question_id": phase16_env["q_ch2"][1]["id"], "order_index": 2, "marks": 1.0},
            ],
        },
    ).json()
    wk_start = client.post(f"/api/v1/student/tests/{wk_test['id']}/start", headers=student_hdr).json()
    assert wk_start["is_chapter_mastery"] is False
    assert wk_start["revision_question_count"] == 0
    assert {q["id"] for q in wk_start["questions"]} == {
        phase16_env["q_ch2"][0]["id"],
        phase16_env["q_ch2"][1]["id"],
    }

    # 23. Historical attempts readable + practice submission records exposure cleanly
    assert client.get(f"/api/v1/student/tests/attempts/{ch2_fail['attempt_id']}", headers=student_hdr).status_code == 200
    prac_res = client.post(
        "/api/v1/student/practice/submit",
        headers=student_hdr,
        json={
            "question_id": phase16_env["q_ch1_b"][0]["id"],
            "selected_option_id": phase16_env["q_ch1_b"][0]["options"][1]["id"],
            "time_taken_seconds": 15,
        },
    )
    assert prac_res.status_code == 201
    with SessionLocal() as db:
        p_exp = db.scalar(
            select(StudentQuestionExposure).where(
                StudentQuestionExposure.student_id == uuid.UUID(phase16_env["student_id"]),
                StudentQuestionExposure.question_id == uuid.UUID(phase16_env["q_ch1_b"][0]["id"]),
            )
        )
        assert p_exp is not None
        assert p_exp.last_exposure_context == "practice"
        assert p_exp.last_is_correct is False
        assert int(p_exp.total_incorrect_attempts) >= 1


def test_adaptive_ranking_priorities_fallback_and_practice_integration(phase16_env):
    client: TestClient = phase16_env["client"]
    SessionLocal = phase16_env["SessionLocal"]
    student_hdr = phase16_env["student_hdr"]
    student_id = uuid.UUID(phase16_env["student_id"])
    math_id = uuid.UUID(phase16_env["math_subj"]["id"])
    ch1, ch2, ch3 = phase16_env["ch1"], phase16_env["ch2"], phase16_env["ch3"]

    # Mark Ch1 & Ch2 as passed in DB cleanly so we can test pure ranking signals & insufficient revision fallback
    with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        for ch, last_practiced, passed_flag in (
            (ch1, now - timedelta(days=25), True),
            (ch2, now - timedelta(days=1), True),
            (ch3, None, False),
        ):
            scm = db.scalar(
                select(StudentChapterMastery).where(
                    StudentChapterMastery.student_id == student_id,
                    StudentChapterMastery.chapter_id == uuid.UUID(ch["id"]),
                )
            )
            if scm is None:
                scm = StudentChapterMastery(
                    student_id=student_id,
                    subject_id=math_id,
                    chapter_id=uuid.UUID(ch["id"]),
                )
                db.add(scm)
            scm.best_mastery_pct = 90.0 if passed_flag else 0.0
            scm.latest_mastery_pct = 90.0 if passed_flag else None
            scm.total_attempts = 1 if passed_flag else 0
            scm.is_passed = passed_flag
            scm.is_unlocked = True
            scm.first_unlocked_at = last_practiced or now
            scm.passed_at = last_practiced
            scm.last_attempted_at = last_practiced

        # 8. Weak concept c1_a vs strong concept c1_b
        db.add(
            ConceptPerformance(
                student_id=student_id,
                concept_id=uuid.UUID(phase16_env["c1_a"]["id"]),
                attempted_count=6,
                correct_count=2,
                incorrect_count=4,
                accuracy_pct=33.33,
                mastery_status="requires_attention",
            )
        )
        db.add(
            ConceptPerformance(
                student_id=student_id,
                concept_id=uuid.UUID(phase16_env["c1_b"]["id"]),
                attempted_count=6,
                correct_count=6,
                incorrect_count=0,
                accuracy_pct=100.0,
                mastery_status="strong",
            )
        )

        # 9 & 11. Make q_ch1_b heavily exposed & correct, while q_ch1_a[0] is missed once & low exposure,
        # and q_ch1_a[1] has zero exposure
        for q in phase16_env["q_ch1_b"]:
            db.add(
                StudentQuestionExposure(
                    student_id=student_id,
                    question_id=uuid.UUID(q["id"]),
                    chapter_id=uuid.UUID(ch1["id"]),
                    concept_id=uuid.UUID(phase16_env["c1_b"]["id"]),
                    exposure_count=4,
                    last_is_correct=True,
                    total_correct_attempts=4,
                    total_incorrect_attempts=0,
                    last_exposed_at=now - timedelta(hours=2),
                )
            )
        db.add(
            StudentQuestionExposure(
                student_id=student_id,
                question_id=uuid.UUID(phase16_env["q_ch1_a"][0]["id"]),
                chapter_id=uuid.UUID(ch1["id"]),
                concept_id=uuid.UUID(phase16_env["c1_a"]["id"]),
                exposure_count=1,
                last_is_correct=False,
                total_correct_attempts=0,
                total_incorrect_attempts=2,
                last_exposed_at=now - timedelta(days=10),
            )
        )
        # Also mark Ch2 questions as high-exposure + strong so Ch1 older + weak + missed + low exposure ranks top!
        db.add(
            ConceptPerformance(
                student_id=student_id,
                concept_id=uuid.UUID(phase16_env["c2"]["id"]),
                attempted_count=6,
                correct_count=6,
                incorrect_count=0,
                accuracy_pct=100.0,
                mastery_status="strong",
            )
        )
        for q in phase16_env["q_ch2"]:
            db.add(
                StudentQuestionExposure(
                    student_id=student_id,
                    question_id=uuid.UUID(q["id"]),
                    chapter_id=uuid.UUID(ch2["id"]),
                    concept_id=uuid.UUID(phase16_env["c2"]["id"]),
                    exposure_count=5,
                    last_is_correct=True,
                    total_correct_attempts=5,
                    total_incorrect_attempts=0,
                    last_exposed_at=now - timedelta(hours=1),
                )
            )
        db.commit()

        # Verify top ranked cumulative revision picks come from weak/missed/older/low-exposure c1_a!
        ranked = select_cumulative_revision_candidates(
            db, student_id, math_id, current_chapter_number=3, limit=2
        )
        assert len(ranked) == 2
        top_ids = {str(r["id"]) for r in ranked}
        assert top_ids.issubset({q["id"] for q in phase16_env["q_ch1_a"]})

    # Verify adaptive practice endpoint includes cumulative_revision_questions cleanly
    weak_res = client.get("/api/v1/student/analytics/weak-concepts", headers=student_hdr)
    assert weak_res.status_code == 200
    cum_list = weak_res.json()["cumulative_revision_questions"]
    assert len(cum_list) >= 1
    assert cum_list[0]["concept_id"] == phase16_env["c1_a"]["id"]

    # 14. Insufficient revision pool fallback: archive all Ch1 & Ch2 questions except 1, then start Ch3 assessment!
    with SessionLocal() as db:
        keep_id = uuid.UUID(phase16_env["q_ch1_a"][0]["id"])
        for q in db.scalars(select(Question)).all():
            if q.concept_id in (
                uuid.UUID(phase16_env["c1_a"]["id"]),
                uuid.UUID(phase16_env["c1_b"]["id"]),
                uuid.UUID(phase16_env["c2"]["id"]),
            ) and q.id != keep_id:
                q.is_active = False
        db.commit()

    ch3_fallback = client.post(f"/api/v1/student/chapters/{ch3['id']}/assessment/start", headers=student_hdr).json()
    # Target 10: only 1 eligible revision question exists, so 1 revision + 9 current Ch3 questions fill total 10!
    assert ch3_fallback["revision_question_count"] == 1
    assert ch3_fallback["current_chapter_question_count"] == 9
    assert len(ch3_fallback["questions"]) == 10
