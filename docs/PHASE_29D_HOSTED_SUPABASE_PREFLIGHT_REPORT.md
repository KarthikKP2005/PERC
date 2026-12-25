# PERC — Phase 29D: Hosted Supabase Read-Only Staging Preflight

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICTLY READ-ONLY (`SET LOCAL TRANSACTION READ ONLY`, `tx_read_only = on`, rolled back)  
**Hosted Database:** PostgreSQL **`17.12`** (Supabase managed; **zero credentials or connection strings printed**)  
**Migration `0014` Status:** **UNAPPLIED** (never executed on hosted Supabase)  
**Final Decision:** **READY WITH LIMITATIONS**

---

## 1. Executive Decision

**READY WITH LIMITATIONS**

Hosted Supabase metadata is **structurally compatible** with the locally remediated Phase 29C `supabase/migrations/0014_security_and_rls_hardening.sql`:
- All **35/35** `public` tables are owned by `postgres` with RLS enabled.
- All **56** columns, **9** prior helper/trigger functions, **5** triggers, and **68** hosted policies match `0014`'s dependencies and reconcile cleanly to **69** policies post-`0014` (`notifications_owner` split into `SELECT` + `UPDATE`).
- `storage.objects.owner` is `uuid` (type-compatible with Phase 29C's `storage.objects.owner = auth.uid()`).
- **Live F-01 confirmed:** Hosted `learning_materials_read_scoped` (from `0004`) currently compiles to `(c.is_published = true) AND (c.is_published = true)` — unpublished material metadata is exposed to direct PostgREST until `0014` is applied.

**Key Limitations Requiring Attention Before/During Staging Deployment:**
1. **`storage.objects` is owned by `supabase_storage_admin`** (`postgres` has `is_super = false` and `has_owner_role = false`). Direct pooler execution of `0014` §6 may fail with permission denied; use the **Supabase Dashboard SQL Editor** or verify storage-policy DDL rights in the staging window.
2. **`supabase_admin` owns separate `pg_default_acl` entries (`arwdDxtm` for `anon` and `authenticated`)**, and PostgreSQL `17.12` includes the **`MAINTAIN` (`m`)** privilege on both `postgres` and `supabase_admin` defaults. `ALTER DEFAULT PRIVILEGES FOR ROLE postgres` in `0014` cannot modify `supabase_admin`-owned defaults and does not revoke `MAINTAIN` (`m`).
3. **`supabase_migrations.schema_migrations` drift:** Only `0001`, `0002`, `0003`, and `0004` are recorded even though `0005`–`0013` schema/tables/policies are live.
4. **Pre-existing `0002`/`0004` unscoped policies** (Section 7) remain outside `0014` scope as a separate defense-in-depth backlog.

---

## 2. Actual Hosted Table Owners

### Session & Key Roles

| Role | `rolsuper` | `rolbypassrls` | `rolcreaterole` | `rolcanlogin` |
|---|---|---|---|---|
| `postgres` *(current session user)* | `false` | `true` | `true` | `true` |
| `supabase_admin` | `true` | `true` | `true` | `true` |
| `service_role` | `false` | `true` | `false` | `false` |
| `authenticator` | `false` | `false` | `false` | `true` |
| `authenticated` | `false` | `false` | `false` | `false` |
| `anon` | `false` | `false` | `false` | `false` |

### `public` Schema Tables (`35` total)

- **Owner:** **`postgres`** for **all 35/35 tables** (`tables_without_rls = []`, `all_rls_enabled = true`).
- Tables: `academic_calendar`, `ai_doubt_messages`, `ai_doubt_sessions`, `assignments`, `attendance`, `chapters`, `classes`, `concept_performance`, `concept_teaching_progress`, `concepts`, `learning_materials`, `notifications`, `parent_profiles`, `question_options`, `questions`, `revision_schedule`, `student_answers`, `student_chapter_mastery`, `student_parent_mapping`, `student_profiles`, `student_question_exposure`, `student_subject_mapping`, `subjects`, `teacher_feedback`, `teacher_interventions`, `teacher_profiles`, `teacher_student_mapping`, `test_attempt_questions`, `test_attempts`, `test_questions`, `tests`, `topic_doubt_messages`, `topic_doubts`, `users`, `weekly_reports`.

### `storage` Schema Tables (`10` total)

- **Owner:** **`supabase_storage_admin`** for **all 10/10 tables**, all with **RLS enabled**:
  `bucket_lifecycle_states`, `buckets`, `buckets_analytics`, `buckets_vectors`, `lifecycle_abandoned_artifacts`, `migrations`, `objects`, `s3_multipart_uploads`, `s3_multipart_uploads_parts`, `vector_indexes`.
- **Policy-modification ownership check on `storage.objects`:**
  `storage_objects_owner = 'supabase_storage_admin'`, `cur_user = 'postgres'`, `has_owner_role = false`, `is_super = false`.

---

## 3. Default ACL Inventory by Owner

Queried `pg_default_acl` for namespace `public` (global `defaclnamespace = 0` returned `[]`; schema `usage_privileges` returned `[]`):

| `defacl_owner` | Object Type | Raw ACL |
|---|---|---|
| `postgres` | `f` (functions) | `postgres=X/postgres` |
| `postgres` | `r` (tables) | `postgres=arwdDxtm/postgres, anon=Dxtm/postgres, authenticated=arwdDxtm/postgres, service_role=arwdDxtm/postgres` |
| `postgres` | `S` (sequences) | `postgres=rwU/postgres` |
| `supabase_admin` | `f` (functions) | `postgres=X/supabase_admin, anon=X/supabase_admin, authenticated=X/supabase_admin, service_role=X/supabase_admin` |
| `supabase_admin` | `r` (tables) | `postgres=arwdDxtm/supabase_admin, anon=arwdDxtm/supabase_admin, authenticated=arwdDxtm/supabase_admin, service_role=arwdDxtm/supabase_admin` |
| `supabase_admin` | `S` (sequences) | `postgres=rwU/supabase_admin, anon=rwU/supabase_admin, authenticated=rwU/supabase_admin, service_role=rwU/supabase_admin` |

*(Legend: `a`=INSERT, `r`=SELECT, `w`=UPDATE, `d`=DELETE, `D`=TRUNCATE, `x`=REFERENCES, `t`=TRIGGER, `m`=MAINTAIN [PG17], `X`=EXECUTE, `U`=USAGE.)*

**Sufficiency of Phase 29C `ALTER DEFAULT PRIVILEGES FOR ROLE postgres`:**
- **Sufficient for future tables created by `postgres`** for `SELECT, INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES` (`arwdDxt`) — matches all PERC migrations (`0001`–`0013` were created by `postgres`).
- **Partially sufficient on PG 17.12:** Does **not** revoke the PG17 `MAINTAIN` (`m`) privilege from `anon` or `authenticated` defaults.
- **NOT sufficient for future tables created by `supabase_admin`:** Separate `supabase_admin` rows retain `arwdDxtm` for `anon` and `authenticated`, and `postgres` lacks permission to modify `supabase_admin`'s defaults. (Note: `postgres` does create all PERC tables, so this only affects platform/extension objects created directly by `supabase_admin`.)

---

## 4. Existing-Table Privilege Matrix (`35` `public` Tables)

| Grantee | `SELECT` | `INSERT` | `UPDATE` | `DELETE` | `TRUNCATE` | `TRIGGER` | `REFERENCES` |
|---|---|---|---|---|---|---|---|
| `PUBLIC` | `0` | `0` | `0` | `0` | `0` | `0` | `0` |
| `anon` | `0` | `0` | `0` | `0` | **`35/35`** | **`35/35`** | **`35/35`** |
| `authenticated` | `35/35` | **`35/35`** | **`35/35`** | **`35/35`** | **`35/35`** | **`35/35`** | **`35/35`** |
| `service_role` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` |
| `postgres` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` | `35/35` |

- **Unexpected `anon` grants:** `anon` has **zero** `SELECT/INSERT/UPDATE/DELETE` on existing tables (already cleaner than worst-case defaults), **but** holds **`TRUNCATE, TRIGGER, REFERENCES`** on **all 35/35 tables** (which `0014` will revoke cleanly!).
- **Unexpected `authenticated` grants:** Holds all 7 privileges on **all 35/35 tables**, including read-only/append-only tables (`student_chapter_mastery`, `test_attempt_questions`, `student_question_exposure`, `ai_doubt_messages`, `student_answers`, `concept_performance`, `revision_schedule`, `weekly_reports`, `topic_doubt_messages`, `notifications`). `0014` revokes the excess write privileges cleanly.
- **Backend/service-role integrity:** Both `postgres` and `service_role` hold all 7 privileges on **35/35 tables** (`tables with <7 privs = 0`).

---

## 5. Storage Schema & Ownership Compatibility

- **Bucket:** `learning-materials` (`public = false`, private).
- **`storage.objects` key columns:**

| Column | `data_type` | `udt_name` | `is_nullable` | Compatibility with `0014` |
|---|---|---|---|---|
| `id` | `uuid` | `uuid` | `NO` | Compatible |
| `bucket_id` | `text` | `text` | `YES` | Compatible |
| `name` | `text` | `text` | `YES` | Compatible (`split_part(name, '/', 1) = c.id::text`) |
| `owner` | **`uuid`** | `uuid` | `YES` | **Type-compatible** with `storage.objects.owner = auth.uid()` |
| `owner_id` | **`text`** | `text` | `YES` | Newer Supabase string representation; unused by `0014` (see note below) |
| `metadata` | `jsonb` | `jsonb` | `YES` | Compatible |

- **Existing hosted `storage.objects` policies (3):**
  1. **`Scoped users can read authorized learning materials` (`SELECT`, `{public}`):** Properly scoped using `lm.is_published = true AND c.is_published = true AND c.is_active = true` plus role helpers.
  2. **`Admins and Teachers can upload learning materials` (`INSERT`, `{public}`):** **Gap** — `WITH CHECK` allows any `admin` or `teacher` without `{chapter_id}/`, `c.is_active`, or `is_teacher_assigned_to_subject`.
  3. **`Admins and Teachers can update learning materials` (`UPDATE`, `{public}`):** **Gap** — `USING` allows any `admin` or `teacher`; **`with_check = null`**; no chapter/ownership check.
- **Ownership note:** Phase 29C's `storage.objects.owner = auth.uid()` is compatible with hosted Supabase (`uuid`). Note that newer Supabase Storage uploads populate both `owner` (`uuid`) and `owner_id` (`text`); verify on staging post-apply that teacher-uploaded objects continue setting `owner` (or switch fallback to `owner_id = auth.uid()::text` if needed). Backend uploads via `service_role` rely on `lm.uploaded_by = auth.uid()`, which handles `owner = NULL`.

---

## 6. Policy Count Reconciliation (`68` Hosted vs. `69` Local Post-`0014`)

- **Hosted baseline (Phase 29A & Phase 29D):** **`68`** `public` policies.
- **Local post-`0014` (Phase 29C):** **`69`** `public` policies.
- **Exact reconciliation (`+1`):**
  - `0014` drops `1` policy (`notifications_owner`, `FOR ALL`) and creates `2` policies (`notifications_owner_select`, `FOR SELECT` + `notifications_owner_mark_read`, `FOR UPDATE`).
  - Every other `0014` replacement is 1-for-1:
    `test_attempts_student_insert`, `ai_messages_student_own` → `ai_messages_student_read`, `doubts_student_insert_own`, `doubts_teacher_read_assigned`, `doubts_teacher_answer_assigned`, `doubt_messages_teacher_read`, `doubt_messages_student_insert`, `doubt_messages_teacher_insert`, `teaching_progress_read_auth` → `teaching_progress_read_scoped`, `taq_read_scoped`, `learning_materials_read_scoped`.
  - **Math:** `68 - 1 + 2 = 69`. **Zero missing, orphaned, or unexpected policies.**

---

## 7. Existing Policy Review (`0002` / `0004` Outside `0014` Scope)

*(Because frontends route exclusively through FastAPI, these represent defense-in-depth risks for direct PostgREST callers holding user JWTs — **not** active FastAPI bypasses.)*

| Table | Policy | Command | Hosted Expression Summary | Severity | Risk / Conflict with 4-Role Model |
|---|---|---|---|---|---|
| `tests` | `tests_read_auth` | `SELECT` | `status = 'published' OR current_app_role() IN ('admin','teacher')` | **MEDIUM** | Any authenticated student/parent sees published tests from unenrolled subjects; teachers see all draft/published tests across subjects |
| `tests` | `tests_staff_write` | `ALL` | `current_app_role() IN ('admin','teacher')` | **HIGH** | Any teacher can modify/delete another teacher's tests across any subject via direct PostgREST |
| `test_questions` | `test_questions_staff` | `ALL` | `current_app_role() IN ('admin','teacher')` | **MEDIUM** | Cross-subject/cross-teacher read/write via direct PostgREST |
| `questions` | `questions_staff_all` | `ALL` | `current_app_role() IN ('admin','teacher')` | **MEDIUM** | Any teacher can read/edit/delete questions across unassigned subjects via direct PostgREST *(students/parents blocked)* |
| `question_options` | `question_options_staff_all` | `ALL` | `current_app_role() IN ('admin','teacher')` | **MEDIUM** | Same cross-subject teacher scope on answer keys *(students/parents blocked)* |
| `attendance` | `attendance_teacher_write` | `ALL` | `is_admin() OR is_teacher_of_student(student_id)` | **LOW/MED** | Missing `subject_id` scope and `teacher_id = auth.uid()` attribution for shared students *(read properly scoped)* |
| `teacher_feedback` | `teacher_feedback_staff_write` | `ALL` | `is_admin() OR is_teacher_of_student(student_id)` | **LOW/MED** | Missing `teacher_id = auth.uid()` attribution *(parent read properly checks `requires_parent_visibility = true`)* |
| `teacher_interventions` | `interventions_staff` | `ALL` | `is_admin() OR is_teacher_of_student(student_id)` | **LOW/MED** | Missing `teacher_id = auth.uid()` attribution for shared students |
| `subjects` | `subjects_read_auth` | `SELECT` | `auth.uid() IS NOT NULL` | **LOW** | Any authenticated user (including inactive) can list all active and archived subjects |
| `assignments` | `assignments_scoped_write` | `ALL` | `is_admin() OR (role='teacher' AND tp.user_id=auth.uid() AND (student_id IS NULL OR is_teacher_of_student(student_id)))` | **LOW/MED** | When `student_id IS NULL` (class-wide), does not verify teacher is assigned to `class_id`/`chapter_id`'s subject |

**Additional live finding confirmed:** `learning_materials_read_scoped` currently compiles to `((c.is_published = true) AND (c.is_published = true) AND ...)` — **live F-01 bug** (plus missing `c.is_active = true`). Applying `0014` fixes this immediately.

---

## 8. Migration `0014` Compatibility Findings

- **Columns (56 checked):** All referenced columns across `test_attempts`, `topic_doubts`, `notifications`, `learning_materials`, `chapters`, `concepts`, and `tests` exist with exact expected names, types, nullability, and defaults.
- **Functions (9 existing + `set_updated_at`):**
  - All 9 (`current_app_role`, `is_admin`, `is_student_owner`, `is_teacher_of_student`, `is_parent_of_student`, `is_teacher_assigned_to_subject`, `is_student_enrolled_in_subject`, `is_parent_linked_to_subject`, `is_teacher_of_student_subject` [new], `guard_topic_doubts_student_update`) are owned by `postgres`, `SECURITY DEFINER = true`, `search_path = public`, with `anon_exec = auth_exec = srv_exec = true`.
  - `set_updated_at()` is `SECURITY INVOKER` with `cfg = NONE` (no `search_path` pinned — INFO).
- **Triggers (5 existing):**
  - `topic_doubts`: `trg_guard_topic_doubts_student_update`, `trg_topic_doubts_updated_at` (correct alphabetical order).
  - `notifications`: `trg_notifications_updated_at` (`trg_guard_notifications_recipient_update` will fire before it alphabetically).
  - `learning_materials`: `trg_learning_materials_updated_at`; `test_attempts`: `trg_test_attempts_updated_at`.
- **Indexes:** `duplicate_indexes = []`. `public.learning_materials` currently has only `learning_materials_pkey`, so `idx_learning_materials_storage_path` is new and safe.
- **Migration tracking drift:** `supabase_migrations.schema_migrations` lists only `['0001', '0002', '0003', '0004']` despite `0005`–`0013` being applied live.
- **Storage DDL permission risk:** Because `storage.objects` is owned by `supabase_storage_admin` (`has_owner_role = false`, `is_super = false` for `postgres`), **do not** run `0014` via direct `DATABASE_URL` pooler without confirming storage-policy DDL rights — use the **Supabase Dashboard SQL Editor** during an approved staging window.

---

## 9. Remaining Risks & Unresolved Questions

- **Storage DDL execution path:** Confirm in Supabase Dashboard SQL Editor whether `postgres` can drop/create `storage.objects` policies (as occurred in `0003`/`0005`), or whether §6 must run separately as an elevated Supabase UI step.
- **PG17 `MAINTAIN` (`m`) privilege:** Consider adding `MAINTAIN` to `0014`'s `REVOKE` statements in a follow-up revision (minor; RLS still blocks data access).
- **`supabase_admin` default ACLs:** Outside `postgres`'s control; only affects future objects created by `supabase_admin`, not PERC migrations.
- **Unrecorded migrations `0005`–`0013`:** Reconcile `supabase_migrations.schema_migrations` manually only if Supabase CLI migrations are adopted in the future.
- **Live F-01 exposure until `0014` is applied:** Hosted `learning_materials_read_scoped` currently exposes unpublished material metadata to direct PostgREST callers.
- **Pre-existing `0002`/`0004` unscoped policies:** Track as a follow-up hardening migration (`0015+`) after `0014` is verified in staging.

---

## 10. Exact Queries Executed (All Read-Only)

Executed via `phase29d_hosted_preflight.py` inside a single `SET LOCAL TRANSACTION READ ONLY;` transaction (`tx_read_only = on`) followed by `ROLLBACK`. Zero application/user rows read; zero writes possible:

1. `SELECT current_user, session_user, rolsuper, rolbypassrls, current_setting('server_version'), current_setting('transaction_read_only')` (`pg_roles`)
2. `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcanlogin FROM pg_roles WHERE rolname IN (...)`
3. `SELECT tableowner, count(*), bool_and(rowsecurity), array_agg(tablename) FROM pg_tables WHERE schemaname = 'public' GROUP BY tableowner`
4. `SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND NOT rowsecurity`
5. `SELECT c.relname, pg_get_userbyid(c.relowner), c.relrowsecurity FROM pg_class c JOIN pg_namespace n ... WHERE n.nspname = 'storage'`
6. `SELECT column_name, data_type, udt_name, is_nullable FROM information_schema.columns WHERE table_schema = 'storage' AND table_name = 'objects'`
7. `SELECT id, name, public FROM storage.buckets`
8. `SELECT policyname, cmd, roles, qual, with_check FROM pg_policies WHERE schemaname = 'storage' AND tablename = 'objects'`
9. `SELECT pg_get_userbyid(d.defaclrole), d.defaclobjtype, d.defaclacl FROM pg_default_acl d` (for `public` and global `defaclnamespace = 0`)
10. `SELECT grantee, privilege_type, count(DISTINCT table_name) FROM information_schema.role_table_grants WHERE table_schema = 'public'` (summary + per-table detail)
11. `SELECT grantee, string_agg(privilege_type, ',') FROM information_schema.usage_privileges WHERE object_schema = 'public'`
12. `SELECT count(*) FROM pg_policies WHERE schemaname = 'public'` and full policy listing from `pg_policies`
13. `SELECT proname, pg_get_function_identity_arguments(oid), proowner, prosecdef, proconfig, has_function_privilege(...) FROM pg_proc`
14. `SELECT relname, tgname, pg_get_triggerdef(oid) FROM pg_trigger` (for `topic_doubts`, `notifications`, `learning_materials`, `test_attempts`)
15. Duplicate-index query on `pg_indexes` + `learning_materials` index listing
16. `storage.objects` owner vs `current_user` `pg_has_role` check
17. `SELECT version FROM supabase_migrations.schema_migrations ORDER BY version`
18. Column metadata check on `information_schema.columns` for 56 `0014`-referenced columns

---

## 11. Local Non-Mutating Regression Results

| Check | Command | Result |
|---|---|---|
| **Backend `pytest` (incl. static `0014` + Phase 29C F-06)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`42 passed, 5 benign warnings, 0 failed`** (`44.68s`) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `15.19s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **Live Supabase mutations / Gemini calls** | — | **None** |

---

## 12. Explicit Compliance Confirmation

- **Migration `0014` was NOT executed on hosted Supabase:** Confirmed (`tx_read_only = on`, zero DDL/DML).
- **No migrations or schema-changing SQL executed:** Confirmed.
- **No live records read (zero PII) or modified:** Confirmed (metadata catalogs + `storage.buckets` only).
- **No live tables, policies, functions, triggers, indexes, roles, or privileges changed:** Confirmed.
- **No Storage objects changed:** Confirmed.
- **No Gemini or external AI API calls occurred:** Confirmed.
- **No secrets, tokens, passwords, keys, or connection strings printed or copied:** Confirmed.
- **No Git operations, commits, pushes, or deployments occurred:** Confirmed.

Stopped after creating this report as instructed. Awaiting explicit review and approval before any staging deployment step.
