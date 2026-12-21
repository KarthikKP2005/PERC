from datetime import datetime, timedelta, timezone
import re
import uuid

from fastapi.testclient import TestClient
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Concept, User
from app.services.cbse_class10_curriculum_data import CBSE_CLASS_10_EXPANSION_CHAPTERS
from app.services.curriculum_content_helpers import parse_revision_sections
from app.services.syllabus_seed_service import CBSE_CLASS_10_SYLLABUS

TEST_JWT_SECRET = "test-phase20-super-secret-jwt-key-32-chars"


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


def _parse_formula_atoms(formula: str) -> dict[str, int]:
    """Simple balanced-equation stoichiometry checker for elementary/parenthesized formulas."""
    # Strip trailing arrow/state markers like (s), (l), (g), (aq)
    cleaned = re.sub(r"\((s|l|g|aq)\)|[↑↓]", "", formula).strip()
    coeff_match = re.match(r"^(\d+)(.+)$", cleaned)
    coeff = int(coeff_match.group(1)) if coeff_match else 1
    body = coeff_match.group(2) if coeff_match else cleaned

    def _parse_group(s: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        i = 0
        while i < len(s):
            if s[i] == "(":
                depth = 1
                j = i + 1
                while j < len(s) and depth > 0:
                    if s[j] == "(":
                        depth += 1
                    elif s[j] == ")":
                        depth -= 1
                    j += 1
                inner = _parse_group(s[i + 1 : j - 1])
                m = re.match(r"^\d+", s[j:])
                mult = int(m.group(0)) if m else 1
                i = j + (len(m.group(0)) if m else 0)
                for el, cnt in inner.items():
                    counts[el] = counts.get(el, 0) + cnt * mult
            elif s[i].isupper():
                m = re.match(r"^([A-Z][a-z]?)(\d*)", s[i:])
                assert m is not None, f"Unparseable token in {s}"
                el = m.group(1)
                cnt = int(m.group(2)) if m.group(2) else 1
                counts[el] = counts.get(el, 0) + cnt
                i += len(m.group(0))
            else:
                i += 1
        return counts

    return {el: cnt * coeff for el, cnt in _parse_group(body).items()}


def _assert_balanced_equation(lhs: str, rhs: str) -> None:
    def _side_atoms(side: str) -> dict[str, int]:
        total: dict[str, int] = {}
        for term in side.split("+"):
            for el, cnt in _parse_formula_atoms(term).items():
                total[el] = total.get(el, 0) + cnt
        return total

    assert _side_atoms(lhs) == _side_atoms(rhs), f"Unbalanced equation: {lhs} -> {rhs}"


def test_phase20_all_100_concepts_quality_uniqueness_and_chemistry_balance():
    all_items = [*CBSE_CLASS_10_SYLLABUS, *CBSE_CLASS_10_EXPANSION_CHAPTERS]
    assert len(all_items) == 28

    math_concepts = []
    sci_concepts = []
    simple_texts = []
    detailed_texts = []

    banned_placeholders = ("todo", "tbd", "lorem ipsum", "coming soon", "placeholder")

    for ch in all_items:
        titles_in_chapter = set()
        for c in ch["concepts"]:
            label = f"{ch['subject_code']} Ch{ch['chapter_number']}.{c['order_index']} {c['title']}"
            assert c["title"].lower() not in titles_in_chapter, f"Duplicate concept title in {label}"
            titles_in_chapter.add(c["title"].lower())

            simple = c["simple_explanation"].strip()
            detailed = c["detailed_explanation"].strip()
            assert len(simple) >= 110, f"Simple explanation too short: {label}"
            assert len(detailed) >= 280, f"Detailed explanation too short: {label}"
            assert simple.lower() != c["title"].lower()
            for bad in banned_placeholders:
                assert bad not in simple.lower() and bad not in detailed.lower(), f"Placeholder in {label}"

            simple_texts.append(simple)
            detailed_texts.append(detailed)

            examples = c["examples"]
            if ch["subject_code"] == "MATH-10":
                math_concepts.append(label)
                assert len(examples) >= 2, f"Maths concept needs >= 2 worked examples: {label}"
            else:
                sci_concepts.append(label)
                assert len(examples) >= 1, f"Science concept needs >= 1 worked example: {label}"

            for ex in examples:
                assert len(ex.get("problem", "").strip()) >= 15
                assert len(ex.get("steps", [])) >= 1
                assert len(ex.get("solution", "").strip()) >= 1

            formulas = c["formulas_definitions"]
            assert len(formulas) >= 2, f"Expected >= 2 formula/definition items: {label}"
            for fd in formulas:
                assert fd.get("label", "").strip()
                assert fd.get("expression", "").strip()
                assert fd.get("notes", "").strip()

            parsed = parse_revision_sections(c["quick_revision_notes"])
            assert len(parsed["important_points"]) >= 2, f"Missing important points in {label}"
            assert len(parsed["quick_revision_bullets"]) >= 5, f"Need >=5 revision bullets in {label}"
            assert len(parsed["common_mistakes"]) >= 2, f"Missing common mistakes in {label}"
            assert len(parsed["exam_preparation"]) >= 1, f"Missing CBSE exam prep in {label}"

    assert len(math_concepts) == 49
    assert len(sci_concepts) == 51
    assert len(set(simple_texts)) == 100
    assert len(set(detailed_texts)) == 100

    # Verify core NCERT balanced chemical equations used in curriculum content
    core_equations = [
        ("2Mg(s) + O2(g)", "2MgO(s)"),
        ("3Fe(s) + 4H2O(g)", "Fe3O4(s) + 4H2(g)"),
        ("2Pb(NO3)2(s)", "2PbO(s) + 4NO2(g) + O2(g)"),
        ("2FeSO4(s)", "Fe2O3(s) + SO2(g) + SO3(g)"),
        ("Na2SO4(aq) + BaCl2(aq)", "BaSO4(s) + 2NaCl(aq)"),
        ("MnO2 + 4HCl", "MnCl2 + 2H2O + Cl2"),
        ("Na2CO3(s) + 2HCl(aq)", "2NaCl(aq) + H2O(l) + CO2(g)"),
        ("Ca(OH)2(aq) + CO2(g)", "CaCO3(s) + H2O(l)"),
        ("Mg(OH)2(s) + 2HCl(aq)", "MgCl2(aq) + 2H2O(l)"),
        ("2NaCl + 2H2O", "2NaOH + Cl2 + H2"),
        ("Al2O3 + 6HCl", "2AlCl3 + 3H2O"),
        ("Al2O3 + 2NaOH", "2NaAlO2 + H2O"),
        ("2ZnS + 3O2", "2ZnO + 2SO2"),
        ("Fe2O3 + 2Al", "2Fe + Al2O3"),
        ("6CO2 + 12H2O", "C6H12O6 + 6O2 + 6H2O"),
    ]
    for lhs, rhs in core_equations:
        _assert_balanced_equation(lhs, rhs)


def test_phase20_api_serialization_and_in_place_refresh_preserves_ids():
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
        db.add(User(id=admin_id, email="admin20@perc.edu", full_name="Admin 20", role="admin"))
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
        subjs = client.get(f"/api/v1/admin/subjects?class_id={cls_id}", headers=admin_hdr).json()
        math = next(s for s in subjs if s["code"] == "MATH-10")
        sci = next(s for s in subjs if s["code"] == "SCI-10")

        student = client.post(
            "/api/v1/admin/students",
            headers=admin_hdr,
            json={
                "email": "s20@perc.edu",
                "full_name": "Student 20",
                "class_id": cls_id,
                "academic_year": "2026-2027",
                "subject_ids": [math["id"], sci["id"]],
            },
        ).json()
        stu_hdr = {"Authorization": f"Bearer {_token(uuid.UUID(student['user_id']))}"}

        math_chs = client.get(f"/api/v1/admin/chapters?subject_id={math['id']}", headers=admin_hdr).json()
        ch1_concepts = client.get(f"/api/v1/admin/concepts?chapter_id={math_chs[0]['id']}", headers=admin_hdr).json()
        c1_id = ch1_concepts[0]["id"]

        # Simulate legacy short text on an existing concept, then verify refresh_content=true upgrades IN PLACE keeping c1_id
        with TestingSessionLocal() as db:
            c1 = db.get(Concept, uuid.UUID(c1_id))
            assert c1 is not None
            c1.simple_explanation = "Legacy short text"
            c1.quick_revision_notes = "Legacy short bullet"
            db.commit()

        r_refresh = client.post(
            f"/api/v1/admin/syllabus/expand-cbse-10/{cls_id}?refresh_content=true",
            headers=admin_hdr,
        )
        assert r_refresh.status_code == 200
        assert r_refresh.json()["chapters_created"] == 0
        assert r_refresh.json()["concepts_created"] == 0

        r_stu_concept = client.get(f"/api/v1/student/concepts/{c1_id}", headers=stu_hdr)
        assert r_stu_concept.status_code == 200
        c_payload = r_stu_concept.json()["concept"]
        assert c_payload["id"] == c1_id
        assert c_payload["simple_explanation"] != "Legacy short text"
        assert len(c_payload["examples"]) >= 2
        assert len(c_payload["formulas_definitions"]) >= 2
        assert len(c_payload["important_points"]) >= 2
        assert len(c_payload["quick_revision_bullets"]) >= 5
        assert len(c_payload["common_mistakes"]) >= 2
        assert len(c_payload["exam_preparation"]) >= 1

    app.dependency_overrides.clear()
