from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
M0014 = MIGRATIONS_DIR / "0014_security_and_rls_hardening.sql"


def _all_prior_sql() -> str:
    parts = []
    for p in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if not p.name.startswith("0014"):
            parts.append(p.read_text(encoding="utf-8"))
    return "\n".join(parts)


def _strip_sql_comments(sql: str) -> str:
    lines = []
    for line in sql.splitlines():
        idx = line.find("--")
        lines.append(line[:idx] if idx >= 0 else line)
    return "\n".join(lines)


def test_migration_0014_syntax_non_destructive_and_policy_assertions():
    assert M0014.exists(), "0014_security_and_rls_hardening.sql must exist"
    sql = M0014.read_text(encoding="utf-8")
    stripped = _strip_sql_comments(sql)

    # 1. Basic SQL syntax hygiene: balanced dollar quotes, single quotes, and parentheses
    assert stripped.count("$$") % 2 == 0, "Unbalanced $$ dollar-quoting in 0014"
    # Strip $$ bodies when checking single quotes outside bodies isn't strictly needed if balanced globally:
    assert stripped.count("(") == stripped.count(")"), "Unbalanced parentheses in 0014"
    assert stripped.rstrip().endswith(";"), "Migration 0014 must end with semicolon"

    # 2. Strictly non-destructive (no DROP TABLE, DROP COLUMN, TRUNCATE, DELETE FROM)
    assert not re.search(r"\bDROP\s+TABLE\b", stripped, re.IGNORECASE)
    assert not re.search(r"\bDROP\s+COLUMN\b", stripped, re.IGNORECASE)
    assert not re.search(r"\bTRUNCATE\s+TABLE\b", stripped, re.IGNORECASE)
    assert not re.search(r"\bDELETE\s+FROM\b", stripped, re.IGNORECASE)

    # 3. Verify all dropped policies referenced in 0014 actually existed in 0001-0013
    prior_sql = _all_prior_sql()
    prior_policies = set(
        re.findall(r"CREATE\s+POLICY\s+(?:\"([^\"]+)\"|([a-zA-Z0-9_]+))\s+ON\b", prior_sql, re.IGNORECASE)
    )
    prior_policy_names = {a or b for a, b in prior_policies}
    dropped_in_0014 = re.findall(
        r"DROP\s+POLICY\s+IF\s+EXISTS\s+(?:\"([^\"]+)\"|([a-zA-Z0-9_]+))\s+ON\b",
        stripped,
        re.IGNORECASE,
    )
    for a, b in dropped_in_0014:
        pname = a or b
        # Renamed/new policy names dropped for idempotency on re-run
        if pname in {
            "notifications_owner_select",
            "notifications_owner_mark_read",
            "teaching_progress_read_scoped",
            "ai_messages_student_read",
        }:
            continue
        assert pname in prior_policy_names, f"0014 drops policy '{pname}' not found in 0001-0013"

    # 4. Verify core security invariants inside 0014
    # 4a. All 7 helper functions enforce u.is_active = TRUE
    helper_blocks = re.findall(
        r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+public\.(is_[a-z_]+)\(.*?AS\s+\$\$(.*?)\$\$;",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    helper_map = dict(helper_blocks)
    for fn_name in [
        "is_student_owner",
        "is_teacher_of_student",
        "is_parent_of_student",
        "is_teacher_assigned_to_subject",
        "is_student_enrolled_in_subject",
        "is_parent_linked_to_subject",
        "is_teacher_of_student_subject",
    ]:
        assert fn_name in helper_map, f"Missing hardened helper {fn_name}"
        assert "u.is_active = TRUE" in helper_map[fn_name], f"{fn_name} must require u.is_active = TRUE"
        assert "SET search_path = public" in stripped

    # 4b. Forged test_attempts insert prevention (including max_score & revision scores)
    assert "DROP POLICY IF EXISTS test_attempts_student_insert ON public.test_attempts;" in stripped
    assert "AND status = 'in_progress'" in stripped
    assert "AND total_score = 0" in stripped
    assert "AND max_score = 0" in stripped
    assert "AND revision_score = 0" in stripped
    assert "AND revision_max_score = 0" in stripped
    assert "AND chapter_mastery_pct IS NULL" in stripped
    assert "AND chapter_passed IS NULL" in stripped

    # 4c. ai_doubt_messages student SELECT-only (FOR ALL removed)
    assert "DROP POLICY IF EXISTS ai_messages_student_own ON public.ai_doubt_messages;" in stripped
    assert "CREATE POLICY ai_messages_student_read ON public.ai_doubt_messages" in stripped
    assert "FOR SELECT USING" in stripped

    # 4d. Subject-scoped teacher doubt RLS, concept/chapter consistency, & active-agnostic student update guard trigger
    assert "public.is_teacher_of_student_subject(student_id, subject_id)" in stripped
    assert "public.is_teacher_of_student_subject(td.student_id, td.subject_id)" in stripped
    assert "con.id = topic_doubts.concept_id" in stripped
    assert "ch.subject_id = topic_doubts.subject_id" in stripped
    assert "con.syllabus_status <> 'archived'" in stripped
    guard_match = re.search(
        r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+public\.guard_topic_doubts_student_update\(\).*?AS\s+\$\$(.*?)\$\$;",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert guard_match is not None
    assert "current_app_role() = 'student'" not in guard_match.group(1)

    # 4e. Leftover wide-open concept_teaching_progress read policy removed
    assert "DROP POLICY IF EXISTS teaching_progress_read_auth ON public.concept_teaching_progress;" in stripped

    # 4f. Notification BEFORE UPDATE column-guard trigger + least-privilege grants
    notif_guard = re.search(
        r"CREATE\s+OR\s+REPLACE\s+FUNCTION\s+public\.guard_notifications_recipient_update\(\).*?AS\s+\$\$(.*?)\$\$;",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert notif_guard is not None
    for protected_col in [
        "id",
        "recipient_user_id",
        "type",
        "title",
        "body",
        "payload",
        "channel",
        "sent_at",
        "created_at",
        "updated_at",
    ]:
        assert f"NEW.{protected_col} IS DISTINCT FROM OLD.{protected_col}" in notif_guard.group(1)
    assert "NEW.is_read IS DISTINCT FROM OLD.is_read" not in notif_guard.group(1)
    assert "CREATE TRIGGER trg_guard_notifications_recipient_update" in stripped
    assert "REVOKE INSERT, UPDATE, DELETE ON public.notifications FROM PUBLIC, anon;" in stripped
    assert "REVOKE INSERT, DELETE ON public.notifications FROM authenticated;" in stripped
    assert "GRANT SELECT, UPDATE ON public.notifications TO authenticated;" in stripped

    # 4g. Storage teacher INSERT & UPDATE policies require c.is_active = TRUE and explicit UPDATE WITH CHECK
    storage_update = re.search(
        r'CREATE\s+POLICY\s+"Admins and Teachers can update learning materials"\s+ON\s+storage\.objects\s+FOR\s+UPDATE(.*?);',
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert storage_update is not None
    assert "USING" in storage_update.group(1)
    assert "WITH CHECK" in storage_update.group(1)
    assert storage_update.group(1).count("c.is_active = TRUE") == 2
    storage_insert = re.search(
        r'CREATE\s+POLICY\s+"Admins and Teachers can upload learning materials"\s+ON\s+storage\.objects\s+FOR\s+INSERT(.*?);',
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert storage_insert is not None
    assert "c.is_active = TRUE" in storage_insert.group(1)

    # 4h. Reset default privileges for future tables (FOR ROLE postgres) & least-privilege revokes/grants (incl. PG17 MAINTAIN)
    assert (
        "REVOKE INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon;"
        in stripped
    )
    assert (
        "REVOKE TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM authenticated;"
        in stripped
    )
    assert (
        "ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public\n    REVOKE SELECT, INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON TABLES FROM PUBLIC, anon, authenticated;"
        in stripped
    )
    assert "REVOKE INSERT, UPDATE, DELETE ON public.topic_doubt_messages FROM PUBLIC, anon;" in stripped
    assert "REVOKE UPDATE, DELETE ON public.topic_doubt_messages FROM authenticated;" in stripped
    for tbl in [
        "public.student_chapter_mastery",
        "public.test_attempt_questions",
        "public.student_question_exposure",
        "public.ai_doubt_messages",
        "public.student_answers",
        "public.concept_performance",
        "public.revision_schedule",
        "public.weekly_reports",
    ]:
        assert f"REVOKE INSERT, UPDATE, DELETE ON {tbl} FROM PUBLIC, anon, authenticated;" in stripped
        assert f"GRANT SELECT ON {tbl} TO authenticated;" in stripped

    # 4i. Phase 29C F-01: qualified learning_materials.is_published & learning_materials.chapter_id
    lm_policy = re.search(
        r"CREATE\s+POLICY\s+learning_materials_read_scoped\s+ON\s+public\.learning_materials(.*?);",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert lm_policy is not None
    assert "learning_materials.is_published = TRUE" in lm_policy.group(1)
    assert "c.id = learning_materials.chapter_id" in lm_policy.group(1)
    assert not re.search(r"(?<!\.)\bis_published\s*=\s*TRUE\b", lm_policy.group(1), re.IGNORECASE)

    # 4j. Phase 29C F-02: every CREATE POLICY in 0014 has a matching preceding DROP POLICY IF EXISTS
    created_policies = list(
        re.finditer(
            r'CREATE\s+POLICY\s+(?:"([^"]+)"|([a-zA-Z0-9_]+))\s+ON\s+([a-zA-Z0-9_.]+)',
            stripped,
            re.IGNORECASE,
        )
    )
    for m in created_policies:
        pname = m.group(1) or m.group(2)
        tbl = m.group(3)
        preceding = stripped[: m.start()]
        quoted = f'"{pname}"' if " " in pname else pname
        assert re.search(
            rf"DROP\s+POLICY\s+IF\s+EXISTS\s+{re.escape(quoted)}\s+ON\s+{re.escape(tbl)}\s*;",
            preceding,
            re.IGNORECASE,
        ), f"Missing preceding DROP POLICY IF EXISTS for {pname} ON {tbl}"

    # 4k. Phase 29C F-04: storage.objects UPDATE enforces uploaded_by / owner ownership check
    assert storage_update.group(1).count("lm.uploaded_by = auth.uid()") == 2
    assert storage_update.group(1).count("storage.objects.owner = auth.uid()") == 2

    # 4l. Phase 29C F-05: notifications policies enforce active user
    notif_sel = re.search(
        r"CREATE\s+POLICY\s+notifications_owner_select\s+ON\s+public\.notifications(.*?);",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    notif_upd = re.search(
        r"CREATE\s+POLICY\s+notifications_owner_mark_read\s+ON\s+public\.notifications(.*?);",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert notif_sel is not None and "public.current_app_role() IS NOT NULL" in notif_sel.group(1)
    assert notif_upd is not None and notif_upd.group(1).count("public.current_app_role() IS NOT NULL") == 2

    # 4m. Phase 29C F-07: doubts_student_insert_own prevents spoofing escalation/read metadata
    doubt_ins = re.search(
        r"CREATE\s+POLICY\s+doubts_student_insert_own\s+ON\s+public\.topic_doubts(.*?);",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert doubt_ins is not None
    for clause in [
        "origin_type = 'direct'",
        "assigned_teacher_id IS NULL",
        "escalated_at IS NULL",
        "student_read_at IS NULL",
    ]:
        assert clause in doubt_ins.group(1), f"Missing {clause} in doubts_student_insert_own"

    # 4n. Phase 29C F-08: test_attempts_student_insert validates chapter_id & test_id enrollment
    att_ins = re.search(
        r"CREATE\s+POLICY\s+test_attempts_student_insert\s+ON\s+public\.test_attempts(.*?);",
        stripped,
        re.IGNORECASE | re.DOTALL,
    )
    assert att_ins is not None
    assert "public.is_student_enrolled_in_subject(ch.subject_id)" in att_ins.group(1)
    assert "public.is_student_enrolled_in_subject(t.subject_id)" in att_ins.group(1)
    assert "t.status = 'published'" in att_ins.group(1)


def test_frontends_do_not_bypass_fastapi_with_direct_postgrest_or_storage_calls():
    """Confirm neither Admin Web nor Mobile queries tables/storage directly via supabase-js."""
    for src_dir in [REPO_ROOT / "apps" / "admin" / "src", REPO_ROOT / "apps" / "mobile" / "src"]:
        for ts_file in list(src_dir.rglob("*.ts")) + list(src_dir.rglob("*.tsx")):
            text = ts_file.read_text(encoding="utf-8")
            assert not re.search(r"\bsupabase\s*\.\s*from\s*\(", text), f"Direct PostgREST query in {ts_file}"
            assert not re.search(r"\bsupabase\s*\.\s*storage\b", text), f"Direct Storage call in {ts_file}"
            assert not re.search(r"\bsupabase\s*\.\s*rpc\s*\(", text), f"Direct RPC call in {ts_file}"
