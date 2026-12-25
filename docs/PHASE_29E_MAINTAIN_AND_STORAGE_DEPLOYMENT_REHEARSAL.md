# PERC — Phase 29E: PostgreSQL 17 MAINTAIN Privilege Hardening & Storage DDL Rehearsal

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL CHANGES + DISPOSABLE LOCAL POSTGRESQL 17 ONLY  
**Hosted Supabase:** **NO CONNECTIONS MADE** (migration tracking referenced strictly from Phase 29D's saved local snapshot)  
**Migration `0014` Status:** **UNAPPLIED**  
**Final Decision:** **READY WITH LIMITATIONS**

---

## 1. Executive Decision

**READY WITH LIMITATIONS**

- **PostgreSQL 17 `MAINTAIN` privilege hardening is complete and verified locally:** `0014` §7 now revokes `MAINTAIN` from `PUBLIC`, `anon`, and `authenticated` on all 35 existing `public` tables and from `postgres`-owned default privileges for future tables (`service_role` and `postgres` retain `35/35` full privileges). All **`127/127`** PG17 RLS/Storage assertions, **`42/42`** backend pytest tests, 2-pass idempotency, transaction rollback, Admin build, Mobile typecheck, and Expo Android export pass.
- **Concrete deployment limitation proven by rehearsal (Storage DDL ownership):** Rehearsing `0014` under a non-superuser role (`hosted_postgres_sim`, mirroring hosted `postgres`: `rolsuper=false`, `rolbypassrls=true`, no membership in `supabase_storage_admin`) **fails** at `storage.objects` with `ERROR: must be owner of relation objects`. By contrast, separating out `storage.objects` policy DDL lets **Part A (`public` §§1–5, index, §7) succeed cleanly (`rc=0`)**. Hosted `storage.objects` policy execution rights **must be verified** before staging deployment — do **not** assume a Dashboard SQL Editor session automatically confers `supabase_storage_admin` ownership.

---

## 2. PostgreSQL 17 `MAINTAIN` Privilege Findings

1. **What `MAINTAIN` controls (PG 17+):** Authorizes table maintenance commands (`VACUUM`, `ANALYZE`, `CLUSTER`, `REINDEX`, `LOCK TABLE`, `REFRESH MATERIALIZED VIEW`). Because `MAINTAIN` is a PostgreSQL extension privilege introduced in PG 17, it does **not** appear in SQL-standard `information_schema.role_table_grants` — it must be checked via `pg_class.relacl` / `pg_default_acl` / `has_table_privilege(..., 'MAINTAIN')`.
2. **Hosted baseline (from Phase 29D local snapshot, PG `17.12`):**
   - `postgres` `pg_default_acl` (`r`): `postgres=arwdDxtm/postgres, anon=Dxtm/postgres, authenticated=arwdDxtm/postgres, service_role=arwdDxtm/postgres` (`m` = `MAINTAIN`).
   - `supabase_admin` `pg_default_acl` (`r`): `postgres=arwdDxtm/supabase_admin, anon=arwdDxtm/supabase_admin, authenticated=arwdDxtm/supabase_admin, service_role=arwdDxtm/supabase_admin`.
3. **Existing tables vs. future defaults (critical distinction):**
   - **`REVOKE ... ON ALL TABLES IN SCHEMA public`** removes `MAINTAIN` from the **35 existing tables** immediately; it does **not** affect tables created later.
   - **`ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public REVOKE ... ON TABLES`** prevents **future tables created by `postgres`** (`0015+`) from inheriting `MAINTAIN` (or `arwdDxt`); it does **not** retroactively alter existing tables and **cannot** alter `supabase_admin`-owned default ACLs.
4. **Compatibility note:** The `MAINTAIN` keyword requires **PostgreSQL 17+** (confirmed on hosted Supabase PG `17.12` and local PG `17`). It would cause a syntax error on PG 16 or earlier.
5. **Preserved roles:** Neither `postgres` (table owner) nor `service_role` is included in any `REVOKE` target.

---

## 3. Exact SQL Changes (`0014_security_and_rls_hardening.sql` §7)

Minimal 3-line addition of `MAINTAIN` in [0014_security_and_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0014_security_and_rls_hardening.sql):

```sql
-- 7. Tighten PostgreSQL table privileges & reset default privileges for future tables (postgres owner role)
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon;
REVOKE TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON ALL TABLES IN SCHEMA public FROM authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    REVOKE SELECT, INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN ON TABLES FROM PUBLIC, anon, authenticated;
```

Updated static assertions in [test_phase18a_migration_0014_static.py](file:///c:/Client/PERC/apps/backend/tests/test_phase18a_migration_0014_static.py) to match all 3 statements verbatim. No other files in `apps/` or migrations `0001`–`0013` were modified.

---

## 4. Existing & Future Privilege Test Results (Local PG17 Suite A)

Simulated the exact Phase 29D hosted PG `17.12` ACL layout (`anon=Dxtm`, `authenticated=arwdDxtm`, `service_role=arwdDxtm`, plus separate `supabase_admin_sim=arwdDxtm`):

| Role | Pre-`0014` (`35` tables) | Post-`0014` (2 passes, `35` tables) |
|---|---|---|
| `PUBLIC` explicit `relacl` | `(NONE)` | **`(NONE)`** |
| `anon` | `MAINTAIN=35/35`, `D=35 x=35 t=35 r=0 a=0 w=0 d=0` | **`MAINTAIN=0/35`, `D=0 x=0 t=0 r=0 a=0 w=0 d=0`** |
| `authenticated` | `MAINTAIN=35/35`, `D=35 x=35 t=35 r=35 a=35 w=35 d=35` | **`MAINTAIN=0/35`, `D=0 x=0 t=0 r=35 a=26 w=26 d=25`** |
| `postgres` | `MAINTAIN=35/35`, all 8 privs `35/35` | **`MAINTAIN=35/35`, all 8 privs `35/35`** |
| `service_role` | `MAINTAIN=35/35`, all 8 privs `35/35` | **`MAINTAIN=35/35`, all 8 privs `35/35`** |

- **Live `ANALYZE public.notifications` (`MAINTAIN`) execution:**
  - `anon`: **DENY/SKIP** (`WARNING: permission denied to analyze "notifications", skipping it`)
  - `authenticated`: **DENY/SKIP** (`WARNING: permission denied to analyze "notifications", skipping it`)
  - `service_role`: **ALLOW**
  - `postgres`: **ALLOW**
- **Future table probes (post-`0014`):**
  - Created by **`postgres`**: `anon` & `authenticated` get `MAINTAIN=false, SELECT=false, INSERT=false, TRUNCATE=false`; `postgres` & `service_role` get `true` for all. (`default_acl`: `postgres | r | service_role=arwdDxtm/postgres`.)
  - Created by **`supabase_admin_sim`**: `anon` & `authenticated` still get `true` for all (expected — `FOR ROLE postgres` cannot alter another role's `pg_default_acl` entry).
- **Transaction rollback dry-run:** **PASS** (`anon MAINTAIN` count restored to `35` after `ROLLBACK`).
- **2-pass idempotency:** **PASS** (`rc=0`).

---

## 5. Storage Ownership Rehearsal Results (Local PG17 Suite B)

Replicated exact Phase 29D hosted role attributes:
- `hosted_postgres_sim`: `rolsuper = false`, `rolbypassrls = true`, `rolcreaterole = true`, `pg_has_role(..., 'supabase_storage_admin_sim', 'USAGE') = false` (owns all 35 `public` tables and all `public` functions).
- `supabase_storage_admin_sim`: `rolsuper = false`, owns `storage` schema, `storage.buckets`, and `storage.objects`.

| Test Scenario | Execution Role | Exit Code | Result / Exact Error |
|---|---|---|---|
| **1. Full `0014` (`BEGIN; ... COMMIT;`)** | `hosted_postgres_sim` | `3` | **FAIL:** `ERROR: must be owner of relation objects` *(transaction rolls back cleanly)* |
| **2. Split Part A (`public` §§1–5, index, §7)** | `hosted_postgres_sim` | `0` | **PASS** (`69` `public` policies active) |
| **3. Split Part B (`storage.objects` DDL)** | `hosted_postgres_sim` | `3` | **FAIL:** `ERROR: must be owner of relation objects` |
| **4a. Split Part B (minimal role, no `auth`/`public` usage)** | `supabase_storage_admin_sim` | `3` | **FAIL:** `ERROR: permission denied for schema auth` |
| **4b. Split Part B (with `USAGE` on `auth`/`public`, `EXECUTE` on helpers, `SELECT` on `chapters`/`learning_materials`)** | `supabase_storage_admin_sim` | `0` | **PASS** (`INSERT` & `UPDATE` both `with_check=true`) |

---

## 6. Exact DDL Execution Limitations & Safe Separation Plan

**Exact statements in `0014` requiring `storage.objects` owner authority (`supabase_storage_admin` or superuser):**
- `DROP POLICY IF EXISTS "Admins and Teachers can upload learning materials" ON storage.objects;`
- `CREATE POLICY "Admins and Teachers can upload learning materials" ON storage.objects FOR INSERT ...`
- `DROP POLICY IF EXISTS "Admins and Teachers can update learning materials" ON storage.objects;`
- `CREATE POLICY "Admins and Teachers can update learning materials" ON storage.objects FOR UPDATE ...`

**Required role & dependency availability:**
- **Role needed:** `supabase_storage_admin` (owns `storage.objects`) **or** a superuser (`supabase_admin`). Neither is accessible directly to our pooler role `postgres` (`has_owner_role = false`, `is_super = false`).
- **Additional grants required if executing as `supabase_storage_admin`:** `USAGE` on `auth` and `public`, `EXECUTE` on `auth.uid()`, `public.is_admin()`, `public.current_app_role()`, `public.is_teacher_assigned_to_subject(UUID)`, and `SELECT` on `public.chapters` and `public.learning_materials`.
- **Hosted uncertainty (do NOT assume):** Although `0003`/`0005` policies currently exist on hosted `storage.objects`, this phase did **not** assume the Supabase Dashboard SQL Editor automatically grants `supabase_storage_admin` ownership. Verify during the staging window whether the chosen execution mechanism is permitted to alter `storage.objects` policies.

**Safe Deployment Separation Plan (for future approved staging window):**
1. **Part A (`0014a` — `public` schema only):** Execute §§1–5, `idx_learning_materials_storage_path`, and §7 in a single `BEGIN; ... COMMIT;` transaction as `postgres` (proven `rc=0` under non-superuser `hosted_postgres_sim`).
2. **Part B (`0014b` — `storage.objects` policies only):** Execute §6 `DROP/CREATE POLICY` statements separately via an explicitly confirmed `storage.objects`-authorized channel (verifying `INSERT`/`UPDATE` `with_check=true` and `qual` immediately after).
3. **Verification before any elevated operation:** Confirm offline backup/snapshot of existing `storage.objects` policies and verify `0014a` succeeded (`69` `public` policies, `learning_materials.is_published = true` in `pg_policies.qual`) before applying `0014b`.

---

## 7. Migration Tracking Reconciliation (`0001`–`0013`, Offline Snapshot Only)

Source: Phase 29D saved local snapshot (`supabase_migrations.schema_migrations` recorded **only `0001`–`0004`**). **Do not infer applied status where individual objects were not inspected.**

| Migration Filename | Expected Primary Objects / Changes | Present in Phase 29D Snapshot? | Tracked in `schema_migrations`? | Status Classification |
|---|---|---|---|---|
| `0001_initial_schema.sql` | 28 core `public` tables, `set_updated_at()`, triggers, indexes | Yes (all 28 tables present in 35-table list) | **Yes (`0001`)** | Verified (tracked + present) |
| `0002_rls_policies.sql` | Helpers + RLS enable + initial policies | Yes (RLS enabled 35/35; helpers & policies present) | **Yes (`0002`)** | Verified (tracked + present) |
| `0003_storage_buckets.sql` | `learning-materials` private bucket + `INSERT`/`UPDATE` policies | Yes (bucket private; `INSERT`/`UPDATE` policies present) | **Yes (`0003`)** | Verified (tracked + present) |
| `0004_rls_hardening.sql` | Subject helpers + scoped `chapters`/`concepts`/`learning_materials`/`assignments` | Yes (`chapters_read_scoped`, `learning_materials_read_scoped`, etc.) | **Yes (`0004`)** | Verified (tracked + present) |
| `0005_storage_and_user_fk_hardening.sql` | `fk_users_auth_users` FK + Storage `SELECT` policy | Storage `SELECT` policy **present**; `fk_users_auth_users` **not queried in 29D** | No | **Partially observed / tracking unverified** |
| `0006_postgres_role_grants.sql` | `GRANT` to `authenticated`/`service_role` + `ALTER DEFAULT PRIVILEGES` | `authenticated` has `arwdDxt` on 35/35 & default ACL exists | No | **Objects consistent / tracking unverified** |
| `0007_topic_doubts.sql` | `public.topic_doubts` + 6 policies | Yes (`topic_doubts` + all 6 policies present) | No | **Objects present / tracking unverified** |
| `0008_ai_doubt_sessions.sql` | `ai_doubt_sessions`, `ai_doubt_messages` + 4 policies | Yes (both tables + all 4 policies present) | No | **Objects present / tracking unverified** |
| `0009_doubt_expiry_and_mark_read.sql` | `topic_doubts.student_read_at`, trigger, `doubts_student_mark_read` | Yes (column, trigger, policy present) | No | **Objects present / tracking unverified** |
| `0010_student_board_and_archive_support.sql` | `student_profiles.education_board`/`other_board_name`, constraints, 3 indexes | **Not queried in 29D** (`student_profiles` columns & checks not inspected) | No | **Unverified** |
| `0011_doubt_threads_escalation_and_soft_expiry.sql` | `topic_doubts` escalation/expiry cols + `topic_doubt_messages` + 5 policies | Yes (`topic_doubt_messages`, `assigned_teacher_id`, `expired_at`, 5 policies present) | No | **Objects present / tracking unverified** |
| `0012_chapter_mastery_and_progression.sql` | `test_attempt_questions`, `student_chapter_mastery`, `test_attempts` mastery cols | Yes (both tables, `scm_read_scoped`, `taq_read_scoped`, `chapter_mastery_pct`, `revision_score` present) | No | **Objects present / tracking unverified** |
| `0013_question_exposure_and_adaptive_revision.sql` | `student_question_exposure` + `sqe_read_scoped` + `exposure_recorded` | `student_question_exposure` & `sqe_read_scoped` **present**; `exposure_recorded` **not queried in 29D** | No | **Partially observed / tracking unverified** |

*Note: Migration tracking was **not** modified. Do not assume `0005`–`0013` are recorded in Supabase CLI state.*

---

## 8. Existing Policy Security Backlog (`0002` / `0004` — Not Modified in 29E)

Prioritized risk register for future remediation (defense-in-depth for direct PostgREST callers; FastAPI already enforces RBAC on `117/117` non-health routes):

| Priority | Severity | Area | Hosted Policy / Gap | Recommended Remediation |
|---|---|---|---|---|
| **1** | **HIGH** | Cross-teacher modification of `tests` | `tests_staff_write` allows any teacher (`role IN ('admin','teacher')`) to edit/delete any other teacher's tests | Scope to `is_admin()` or `(teacher_id matches auth.uid() AND is_teacher_assigned_to_subject(subject_id))` |
| **2** | **MEDIUM** | Cross-subject `test_questions` access | `test_questions_staff` allows any teacher full access across all subjects | Join `public.tests t` and enforce `is_admin()` or teacher ownership/subject assignment |
| **3** | **MEDIUM** | Cross-subject `questions` & `question_options` | `questions_staff_all` / `question_options_staff_all` allow any teacher full access across unassigned subjects | Join `concepts → chapters` and enforce `is_teacher_assigned_to_subject(ch.subject_id)` |
| **4** | **LOW/MED** | `attendance` attribution & subject scope | `attendance_teacher_write` checks `is_teacher_of_student(student_id)` only | Enforce `teacher_id` matches `auth.uid()` and `is_teacher_of_student_subject(student_id, subject_id)` (when `subject_id IS NOT NULL`) |
| **5** | **LOW/MED** | `teacher_feedback` & `teacher_interventions` attribution | `teacher_feedback_staff_write` / `interventions_staff` omit `teacher_id` check | Require `teacher_id` matches `auth.uid()` for non-admin writes |
| **6** | **LOW/MED** | Class-wide `assignments` scope | `assignments_scoped_write` allows `student_id IS NULL` without verifying teacher assignment to `chapter_id`'s subject | Join `chapters` and require `is_teacher_assigned_to_subject(ch.subject_id)` |
| **7** | **LOW** | `subjects` visibility for inactive users | `subjects_read_auth` uses `auth.uid() IS NOT NULL` | Require `current_app_role() IS NOT NULL` and active/scoped visibility for students/parents/teachers |

**Recommendation:** Keep **`0014`** focused and minimal for staging deployment first; handle items **1–7** in a separate, dedicated **migration `0015_staff_and_curriculum_rls_hardening.sql`** (or Phase 29F design/local test phase before staging `0015`).

---

## 9. Regression Testing Results

| Check | Command / Environment | Result |
|---|---|---|
| **PG17 Suite A (`MAINTAIN` + default ACL + rollback + 2-pass idempotency)** | `pg17_phase29e_rehearsal.py` | **PASS** (`anon=0/35`, `auth=0/35`, `postgres=35/35`, `service_role=35/35`, `ANALYZE` denied/skipped for `anon`/`auth`, 2-pass `rc=0`, rollback `PASS`) |
| **PG17 Suite B (hosted ownership & split deployment rehearsal)** | `pg17_phase29e_rehearsal.py` | **PASS** (full `0014` fails as `hosted_postgres_sim` with `must be owner of relation objects`; Part A `public` passes `rc=0`; Part B passes only as `supabase_storage_admin_sim` with required `auth`/`public` grants) |
| **PG17 4-role RLS & Storage matrix (re-run with `MAINTAIN`)** | `pg17_rls_verify_29c.py` | **`127/127` PASSED, `0` FAILED** (`23/23` Storage assertions) |
| **Backend `pytest` (Phases 1–28 + 18A static + 29C F-06)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`42 passed, 5 benign warnings, 0 failed`** (`44.73s`) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `15.41s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |

---

## 10. Remaining Deployment Prerequisites

1. Capture offline pre-deployment snapshot of hosted `pg_proc`, `pg_policies`, `storage.objects` policies, `pg_trigger`, `pg_class.relacl`, and `pg_default_acl`.
2. Confirm how **`storage.objects` policies (Part B)** will be applied safely given `supabase_storage_admin` ownership (do not assume Dashboard SQL Editor automatically succeeds without checking).
3. Decide whether to deploy `0014` as **Part A (`public` only) + Part B (`storage.objects`)** or single file if the staging execution channel supports both.
4. *(Separate backlog)* Address `0002`/`0004` policies in migration **`0015`**, check `0010` columns / `fk_users_auth_users` / `exposure_recorded` read-only if full migration tracking reconciliation is needed, and remember `supabase_admin` default ACLs are separate from `postgres`.

---

## Final Decision

**READY WITH LIMITATIONS**

*Migration `0014` is locally hardened (including PostgreSQL 17 `MAINTAIN` revokes) and thoroughly verified on disposable PG17 (`127/127`, 2-pass idempotency, rollback) and full app regressions (`42/42` pytest, Admin build, Mobile typecheck, Expo Android export). Staging deployment still requires explicit approval and confirming the `supabase_storage_admin`-owned `storage.objects` DDL execution path.*

---

## 11. Explicit Safety Compliance Confirmation

- **Hosted Supabase connections:** **NONE** (zero network connections to hosted Supabase).
- **Migration `0014` applied to live DB:** **NO** (remains unapplied locally).
- **Live policies, privileges, tables, records, or migration tracking modified:** **NO**.
- **Gemini API calls:** **NONE**.
- **Secrets or credentials exposed:** **NONE**.
- **Git operations, commits, pushes, or deployments:** **NONE**.
- **Disposable PG17 stopped & temp databases/roles removed:** **Confirmed** (`perc_29e_a`, `perc_29e_b`, `perc_test_29c`, `hosted_postgres_sim`, `supabase_storage_admin_sim`, `supabase_admin_sim` dropped; server stopped).

Stopped after producing this report. Waiting for review and explicit approval.
