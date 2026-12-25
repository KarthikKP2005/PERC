from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
M0015 = MIGRATIONS_DIR / "0015_staff_and_curriculum_rls_hardening.sql"


def _strip_sql_comments(sql: str) -> str:
    return "\n".join(line.split("--", 1)[0] for line in sql.splitlines())


def _prior_policy_names() -> set[str]:
    names: set[str] = set()
    for p in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if p.name.startswith("0015"):
            continue
        txt = _strip_sql_comments(p.read_text(encoding="utf-8"))
        for a, b in re.findall(r'CREATE\s+POLICY\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\b', txt, re.I):
            names.add(a or b)
    return names


def test_migration_0015_syntax_dependency_and_policy_invariants():
    assert M0015.exists(), "0015_staff_and_curriculum_rls_hardening.sql must exist"
    sql = M0015.read_text(encoding="utf-8")
    stripped = _strip_sql_comments(sql)

    # 1. Syntax hygiene & non-destructive DDL
    assert stripped.count("$$") % 2 == 0
    assert stripped.count("(") == stripped.count(")")
    assert stripped.rstrip().endswith(";")
    assert not re.search(r"\bDROP\s+TABLE\b", stripped, re.I)
    assert not re.search(r"\bDROP\s+COLUMN\b", stripped, re.I)
    assert not re.search(r"\bTRUNCATE\s+TABLE\b", stripped, re.I)
    assert not re.search(r"\bDELETE\s+FROM\b", stripped, re.I)
    assert not re.search(r"\bDISABLE\s+ROW\s+LEVEL\s+SECURITY\b", stripped, re.I)

    # 2. Explicit 0014 dependency guard (no silent duplication of 0014)
    assert "to_regprocedure('public.is_teacher_of_student_subject(uuid,uuid)')" in stripped

    # 3. Never confuse teacher_profiles(id) FK with auth.uid()
    assert not re.search(r"\bteacher_id\s*=\s*auth\.uid\(\)", stripped, re.I)

    # 4. Helper security properties
    fn = re.search(
        r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+public\.is_current_teacher_profile\(target_teacher_id\s+UUID\).*?AS\s+\$\$(.*?)\$\$;",
        stripped,
        re.I | re.S,
    )
    assert fn is not None
    assert "tp.user_id = auth.uid()" in fn.group(1)
    assert "u.is_active = TRUE" in fn.group(1)
    assert "SET search_path = public" in stripped
    assert "REVOKE EXECUTE ON FUNCTION public.is_current_teacher_profile(UUID) FROM PUBLIC, anon;" in stripped
    assert "GRANT EXECUTE ON FUNCTION public.is_current_teacher_profile(UUID) TO authenticated, service_role;" in stripped

    # 5. Every CREATE POLICY has a matching preceding DROP POLICY IF EXISTS
    created = list(
        re.finditer(
            r'CREATE\s+POLICY\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\s+([a-zA-Z0-9_.]+)',
            stripped,
            re.I,
        )
    )
    assert len(created) >= 28
    created_names = {m.group(1) or m.group(2) for m in created}
    for m in created:
        pname = m.group(1) or m.group(2)
        tbl = m.group(3)
        preceding = stripped[: m.start()]
        assert re.search(
            rf"DROP\s+POLICY\s+IF\s+EXISTS\s+{re.escape(pname)}\s+ON\s+{re.escape(tbl)}\s*;",
            preceding,
            re.I,
        ), f"Missing DROP POLICY IF EXISTS for {pname} ON {tbl}"

    # 6. Every dropped policy either existed in 0001-0014 or is recreated in 0015
    prior = _prior_policy_names()
    for a, b in re.findall(r'DROP\s+POLICY\s+IF\s+EXISTS\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\b', stripped, re.I):
        pname = a or b
        assert pname in prior or pname in created_names, f"Unknown dropped policy {pname}"

    # 7. All 9 target tables replaced (tests, test_questions, questions, question_options,
    #    attendance, teacher_feedback, teacher_interventions, assignments, subjects)
    for old_pol in [
        "tests_read_auth",
        "tests_staff_write",
        "test_questions_staff",
        "questions_staff_all",
        "question_options_staff_all",
        "attendance_teacher_write",
        "teacher_feedback_staff_write",
        "interventions_staff",
        "assignments_scoped_write",
        "subjects_read_auth",
    ]:
        assert f"DROP POLICY IF EXISTS {old_pol} ON" in stripped
