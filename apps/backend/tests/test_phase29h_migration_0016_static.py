from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
M0016 = MIGRATIONS_DIR / "0016_remaining_rls_hardening.sql"


def _strip_sql_comments(sql: str) -> str:
    return "\n".join(line.split("--", 1)[0] for line in sql.splitlines())


def _prior_policy_names() -> set[str]:
    names: set[str] = set()
    for p in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if p.name.startswith("0016"):
            continue
        txt = _strip_sql_comments(p.read_text(encoding="utf-8"))
        for a, b in re.findall(r'CREATE\s+POLICY\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\b', txt, re.I):
            names.add(a or b)
    return names


def test_migration_0016_syntax_dependencies_and_invariants():
    assert M0016.exists(), "0016_remaining_rls_hardening.sql must exist"
    sql = M0016.read_text(encoding="utf-8")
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

    # 2. Precondition guards for both 0014 and 0015
    assert "to_regprocedure('public.is_teacher_of_student_subject(uuid,uuid)')" in stripped
    assert "to_regprocedure('public.is_current_teacher_profile(uuid)')" in stripped

    # 3. Never compare teacher_id directly against auth.uid()
    assert not re.search(r"\bteacher_id\s*=\s*auth\.uid\(\)", stripped, re.I)

    # 4. Every CREATE POLICY has a matching preceding DROP POLICY IF EXISTS
    created = list(
        re.finditer(
            r'CREATE\s+POLICY\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\s+([a-zA-Z0-9_.]+)',
            stripped,
            re.I,
        )
    )
    assert len(created) >= 15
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

    prior = _prior_policy_names()
    for a, b in re.findall(r'DROP\s+POLICY\s+IF\s+EXISTS\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\b', stripped, re.I):
        pname = a or b
        assert pname in prior or pname in created_names, f"Unknown dropped policy {pname}"

    # 5. All G-01..G-06 policies replaced
    for old_pol in [
        "classes_read_auth",
        "academic_calendar_read_auth",
        "teacher_profiles_read",
        "teaching_progress_scoped_write",
        "learning_materials_teacher_write_assigned",
        "users_select_self_or_admin",
        "student_profiles_read_authorized",
        "parent_profiles_read",
        "tsm_read_scoped",
        "spm_parent_read",
    ]:
        assert f"DROP POLICY IF EXISTS {old_pol} ON" in stripped

    # 6. G-07 EXECUTE revokes + G-08 set_updated_at search_path
    for sig in [
        "public.current_app_role()",
        "public.is_admin()",
        "public.is_student_owner(UUID)",
        "public.is_teacher_of_student(UUID)",
        "public.is_parent_of_student(UUID)",
        "public.is_teacher_assigned_to_subject(UUID)",
        "public.is_student_enrolled_in_subject(UUID)",
        "public.is_parent_linked_to_subject(UUID)",
        "public.is_teacher_of_student_subject(UUID, UUID)",
        "public.guard_topic_doubts_student_update()",
        "public.guard_notifications_recipient_update()",
        "public.set_updated_at()",
        "public.is_teacher_mapped_to_current_viewer(UUID)",
    ]:
        assert f"REVOKE EXECUTE ON FUNCTION {sig} FROM PUBLIC, anon;" in stripped
        assert f"GRANT EXECUTE ON FUNCTION {sig} TO authenticated, service_role;" in stripped

    set_upd = re.search(
        r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+public\.set_updated_at\(\).*?AS\s+\$\$(.*?)\$\$;",
        stripped,
        re.I | re.S,
    )
    assert set_upd is not None
    assert "SET search_path = public" in stripped[: set_upd.end()]
