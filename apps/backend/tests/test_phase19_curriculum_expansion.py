import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Question, StudentChapterMastery, User

TEST_JWT_SECRET = "test-phase19-super-secret-jwt-key-32-chars"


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


EXPECTED_MATHS_CHAPTERS = {
    1: "Real Numbers",
    2: "Polynomials",
    3: "Pair of Linear Equations in Two Variables",
    4: "Quadratic Equations",
    5: "Arithmetic Progressions",
    6: "Coordinate Geometry",
    7: "Triangles",
    8: "Circles",
    9: "Introduction to Trigonometry",
    10: "Some Applications of Trigonometry",
    11: "Areas Related to Circles",
    12: "Surface Areas and Volumes",
    13: "Statistics",
    14: "Probability",
}

EXPECTED_MATHS_SUBTOPICS_CH2_TO_14 = {
    2: ["Geometrical meaning of zeros", "Relationship between zeros and coefficients", "Quadratic polynomials"],
    3: ["Graphical method", "Substitution method", "Elimination method", "Consistency of equations", "Word problems"],
    4: ["Factorisation", "Quadratic formula", "Nature of roots", "Real roots and applications"],
    5: ["General term", "Sum of the first n terms", "Applications of arithmetic progressions"],
    6: ["Distance formula", "Section formula for internal division"],
    7: ["Similar figures", "Basic Proportionality Theorem", "Criteria for similarity of triangles", "Areas of similar triangles", "Pythagoras theorem and its converse"],
    8: ["Tangent to a circle", "Theorems related to tangents", "Tangents from an external point"],
    9: ["Trigonometric ratios", "Ratios of 30°, 45° and 60°", "Trigonometric identities"],
    10: ["Heights and distances", "Problems involving angles of elevation and depression"],
    11: ["Circumference and area", "Areas of sectors and segments", "Central angles of 60°, 90° and 120°"],
    12: ["Cube and cuboid", "Cylinder and cone", "Sphere and hemisphere", "Combinations of solids"],
    13: ["Mean of grouped data", "Median", "Mode", "Direct method", "Assumed-mean method", "Step-deviation method"],
    14: ["Classical definition of probability", "Simple probability problems"],
}

EXPECTED_SCIENCE_CHAPTERS = {
    1: ("Chemical Reactions and Equations", 1, "Chemical Substances: Nature & Behaviour", 25),
    2: ("Acids, Bases & Salts", 1, "Chemical Substances: Nature & Behaviour", 25),
    3: ("Metals & Non-metals", 1, "Chemical Substances: Nature & Behaviour", 25),
    4: ("Carbon Compounds", 1, "Chemical Substances: Nature & Behaviour", 25),
    5: ("Life Processes", 2, "World of Living", 25),
    6: ("Control & Coordination", 2, "World of Living", 25),
    7: ("Reproduction", 2, "World of Living", 25),
    8: ("Heredity & Evolution", 2, "World of Living", 25),
    9: ("Light", 3, "Natural Phenomenon", 12),
    10: ("Human Eye & Vision", 3, "Natural Phenomenon", 12),
    11: ("Electricity", 4, "Effects of Current", 13),
    12: ("Magnetic Effects of Current", 4, "Effects of Current", 13),
    13: ("Sources of Energy", 5, "Natural Resources", 5),
    14: ("Environment", 5, "Natural Resources", 5),
}

EXPECTED_SCIENCE_SUBTOPICS_CH2_TO_14 = {
    2: ["Properties", "pH", "Everyday applications", "Preparation of common salts"],
    3: ["Properties", "Reactivity series", "Ionic compounds", "Corrosion"],
    4: ["Covalent bonding", "Homologous series", "Nomenclature", "Chemical properties", "Ethanol", "Ethanoic acid", "Soaps and detergents"],
    5: ["Nutrition", "Respiration", "Transport", "Excretion"],
    6: ["Nervous system", "Reflex actions", "Hormones"],
    7: ["Asexual reproduction", "Sexual reproduction", "Reproductive health"],
    8: ["Mendel's laws", "Sex determination"],
    9: ["Reflection", "Refraction", "Spherical mirrors and lenses", "Mirror formula", "Lens formula", "Magnification"],
    10: ["Defects of vision", "Correction of vision defects"],
    11: ["Ohm's law", "Resistance", "Series circuits", "Parallel circuits", "Heating effects of electric current"],
    12: ["Magnetic fields", "Electromagnets", "Electric motor"],
    13: ["Renewable sources", "Non-renewable sources"],
    14: ["Ecosystems", "Waste management"],
}


def test_phase19_complete_14_chapter_cbse_expansion_idempotency_and_progression():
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
        db.add(User(id=admin_id, email="admin19@perc.edu", full_name="Admin 19", role="admin"))
        db.commit()

    admin_hdr = {"Authorization": f"Bearer {_token(admin_id)}"}
    with TestClient(app) as client:
        cls = client.post(
            "/api/v1/admin/classes",
            headers=admin_hdr,
            json={"name": "Class 10", "board": "CBSE", "academic_year": "2026-2027"},
        ).json()
        cls_id = cls["id"]

        # Step 1: Initialize Chapter 1 baseline (preserves Day 2 baseline behavior)
        init1 = client.post(f"/api/v1/admin/syllabus/initialize-cbse-10/{cls_id}", headers=admin_hdr)
        assert init1.status_code == 200
        assert init1.json()["chapters_created"] == 2

        subjs = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjs if s["code"] == "MATH-10")
        sci = next(s for s in subjs if s["code"] == "SCI-10")

        math_ch1_before = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()[0]
        sci_ch1_before = client.get(f"/api/v1/admin/chapters?subject_id={sci['id']}", headers=admin_hdr).json()[0]
        math_c1_before = client.get(f"/api/v1/admin/concepts?chapter_id={math_ch1_before['id']}", headers=admin_hdr).json()
        sci_c1_before = client.get(f"/api/v1/admin/concepts?chapter_id={sci_ch1_before['id']}", headers=admin_hdr).json()

        # Enroll a student & teacher BEFORE expanding curriculum to test progress preservation
        teacher = client.post(
            "/api/v1/admin/teachers",
            headers=admin_hdr,
            json={"email": "t19@perc.edu", "full_name": "Teacher 19", "subject_expertise": ["Mathematics", "Science"]},
        ).json()
        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "s19@perc.edu",
                "full_name": "Student 19",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"], sci["id"]],
            },
        ).json()
        client.post(
            "/api/v1/admin/allocations/teacher-student",
            headers=admin_hdr,
            json={
                "teacher_id": teacher["teacher_id"],
                "student_id": student["student_id"],
                "subject_id": sci["id"],
                "academic_year": "2026-2027",
            },
        )
        stu_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"}
        tea_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(teacher['user_id']))}"}

        # Trigger initial student academic fetch so Ch1 mastery rows exist before expansion
        r_pre = client.get("/api/v1/student/academic", headers=stu_hdr)
        assert r_pre.status_code == 200
        assert len(r_pre.json()["chapters"]) == 2

        # Step 2: Expand to complete 14 Maths & 14 Science chapters
        exp1 = client.post(f"/api/v1/admin/syllabus/expand-cbse-10/{cls_id}", headers=admin_hdr)
        assert exp1.status_code == 200
        assert exp1.json()["subjects_created"] == 0
        assert exp1.json()["chapters_created"] == 26
        expected_new_concepts = sum(len(v) for v in EXPECTED_MATHS_SUBTOPICS_CH2_TO_14.values()) + sum(
            len(v) for v in EXPECTED_SCIENCE_SUBTOPICS_CH2_TO_14.values()
        )
        assert expected_new_concepts == 92
        assert exp1.json()["concepts_created"] == expected_new_concepts

        # Idempotent re-run creates zero duplicates
        exp2 = client.post(f"/api/v1/admin/syllabus/expand-cbse-10/{cls_id}", headers=admin_hdr)
        assert exp2.status_code == 200
        assert exp2.json()["subjects_created"] == 0
        assert exp2.json()["chapters_created"] == 0
        assert exp2.json()["concepts_created"] == 0

        # Verify Maths: 14 chapters, Ch 1 ID & concepts preserved, Ch 2..14 exact titles & subtopics
        math_chapters = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
        assert len(math_chapters) == 14
        assert [c["chapter_number"] for c in math_chapters] == list(range(1, 15))
        assert math_chapters[0]["id"] == math_ch1_before["id"]
        assert math_chapters[0]["glimpse"] == math_ch1_before["glimpse"]
        math_c1_after = client.get(f"/api/v1/admin/concepts?chapter_id={math_chapters[0]['id']}", headers=admin_hdr).json()
        assert [c["id"] for c in math_c1_after] == [c["id"] for c in math_c1_before]

        for ch in math_chapters:
            assert ch["title"] == EXPECTED_MATHS_CHAPTERS[ch["chapter_number"]]
            if ch["chapter_number"] >= 2:
                cons = client.get(f"/api/v1/admin/concepts?chapter_id={ch['id']}", headers=admin_hdr).json()
                assert [c["order_index"] for c in cons] == list(range(1, len(cons) + 1))
                assert [c["title"] for c in cons] == EXPECTED_MATHS_SUBTOPICS_CH2_TO_14[ch["chapter_number"]]

        # Verify Science: 14 chapters, 5 Units & marks, Ch 1 ID & concepts preserved, Ch 2..14 exact subtopics
        sci_chapters = client.get(f"/api/v1/admin/chapters?subject_id={sci['id']}", headers=admin_hdr).json()
        assert len(sci_chapters) == 14
        assert [c["chapter_number"] for c in sci_chapters] == list(range(1, 15))
        assert sci_chapters[0]["id"] == sci_ch1_before["id"]
        assert sci_chapters[0]["glimpse"] == sci_ch1_before["glimpse"]
        sci_c1_after = client.get(f"/api/v1/admin/concepts?chapter_id={sci_chapters[0]['id']}", headers=admin_hdr).json()
        assert [c["id"] for c in sci_c1_after] == [c["id"] for c in sci_c1_before]

        for ch in sci_chapters:
            exp_title, exp_unit_num, exp_unit_name, exp_unit_marks = EXPECTED_SCIENCE_CHAPTERS[ch["chapter_number"]]
            assert ch["title"] == exp_title
            assert ch["unit_number"] == exp_unit_num
            assert ch["unit_name"] == exp_unit_name
            assert ch["unit_marks"] == exp_unit_marks
            if ch["chapter_number"] >= 2:
                cons = client.get(f"/api/v1/admin/concepts?chapter_id={ch['id']}", headers=admin_hdr).json()
                assert [c["order_index"] for c in cons] == list(range(1, len(cons) + 1))
                assert [c["title"] for c in cons] == EXPECTED_SCIENCE_SUBTOPICS_CH2_TO_14[ch["chapter_number"]]

        # Teacher bundle: receives Science 14 chapters with unit metadata & subtopics (scoped only to assigned Science)
        tea_bundle = client.get("/api/v1/teacher/academic", headers=tea_hdr).json()
        assert [s["code"] for s in tea_bundle["subjects"]] == ["SCI-10"]
        assert len(tea_bundle["chapters"]) == 14
        assert tea_bundle["chapters"][8]["unit_number"] == 3
        assert tea_bundle["chapters"][8]["unit_marks"] == 12

        # Student bundle: sees 14 Maths + 14 Science chapters in syllabus order; Ch 2-14 stay LOCKED!
        stu_bundle = client.get("/api/v1/student/academic", headers=stu_hdr).json()
        math_stu = [c for c in stu_bundle["chapters"] if c["subject_id"] == math["id"]]
        sci_stu = [c for c in stu_bundle["chapters"] if c["subject_id"] == sci["id"]]
        assert len(math_stu) == 14 and len(sci_stu) == 14
        assert math_stu[0]["is_unlocked"] is True
        assert all(c["is_unlocked"] is False for c in math_stu[1:])
        assert sci_stu[0]["is_unlocked"] is True
        assert all(c["is_unlocked"] is False for c in sci_stu[1:])
        assert sci_stu[10]["unit_name"] == "Effects of Current"
        assert sci_stu[10]["unit_marks"] == 13

        # Direct API attempt to open newly added locked Chapter 2 returns 403
        r_locked = client.get(f"/api/v1/student/chapters/{math_stu[1]['id']}", headers=stu_hdr)
        assert r_locked.status_code == 403

        # Admin archive/restore still works on subjects cleanly
        assert client.post(f"/api/v1/admin/subjects/{math['id']}/archive", headers=admin_hdr).status_code == 200
        assert client.post(f"/api/v1/admin/subjects/{math['id']}/restore", headers=admin_hdr).status_code == 200

    app.dependency_overrides.clear()
