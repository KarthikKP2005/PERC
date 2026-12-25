# PERC — Phase 29C: Security Defect Remediation & PostgreSQL 17 Revalidation

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL CODE CHANGES + ISOLATED DATABASE TESTING ONLY  
**Database Test Environment:** Disposable local **PostgreSQL 17** (`127.0.0.1:55432`, stopped and test database dropped after completion)  
**Migration `0014` Live Status:** **UNAPPLIED** (local edits only; never executed against live Supabase)  
**Final Decision:** **READY FOR FURTHER STAGING REVIEW**

---

## 1. Findings & Resolution Summary (F-01 through F-08)

All eight Phase 29B findings have been remediated locally and verified via disposable PostgreSQL 17 (`127/127` assertions passing) and the backend `pytest` suite (`42/42` passing).

| ID | Severity | Finding | Status | Verification Evidence |
|---|---|---|---|---|
| **F-01** | **HIGH** | Unqualified `is_published` shadowing in `learning_materials_read_scoped` | **FIXED** | PG17 `pg_policies.qual` compiles to `(learning_materials.is_published = true) AND (c.is_published = true) AND (c.is_active = true)`; Student A & Parent A blocked (`count=0`) on unpublished material, allowed (`count=1`) on published active material |
| **F-02** | **HIGH** | Missing `DROP POLICY IF EXISTS ai_messages_student_read` breaking idempotency | **FIXED** | Static check verifies every `CREATE POLICY` in `0014` has a preceding `DROP POLICY IF EXISTS`; PG17 2nd consecutive pass exited `0` |
| **F-03** | **MEDIUM** | Incomplete `ALTER DEFAULT PRIVILEGES` & lingering `anon` write grants under Supabase-like ACLs | **FIXED** | PG17 post-`0014`: `anon_write_privs_existing = (NONE)`, `auth_dxt_privs_existing = (NONE)`, `topic_doubt_messages` `anon:SELECT` only, `future_table_probe_postgres = (NONE)` *(see Section 6 for `supabase_admin` caveat)* |
| **F-04** | **MEDIUM** | `storage.objects` `UPDATE` allowed co-teacher overwrite in the same chapter | **FIXED** | PG17: Math 2 updating Math 1's DB-backed or orphan object returns `0 row(s)`; Math 1 renaming onto Math 2's path is denied; Math 1 & Math 2 update own objects; Admin updates any object |
| **F-05** | **MEDIUM** | `notifications` `SELECT`/`UPDATE` policies omitted active-user check | **FIXED** | PG17: Inactive student reads `0` rows and updates `0 row(s)`; active student reads `1` row and marks `is_read=TRUE` (`updated_at` advances) |
| **F-06** | **MEDIUM** | FastAPI teacher material routes lacked `chapter.is_active` and `storage_path` prefix checks | **FIXED** | New `test_phase29c_material_security.py` verifies inactive-chapter `404` on upload/create, `400` on 16 malformed/traversal/cross-chapter/encoded `POST` paths and 4 `PATCH` paths, `403` on co-teacher DB edit, and valid upload/signed URL flow (mocked `httpx`) |
| **F-07** | **LOW** | `doubts_student_insert_own` allowed spoofing `origin_type`, `assigned_teacher_id`, `escalated_at`, `student_read_at` | **FIXED** | PG17: all 4 spoof attempts denied by RLS; legitimate direct open doubt succeeds |
| **F-08** | **LOW** | `test_attempts_student_insert` omitted enrollment/status checks for `chapter_id` and `test_id` | **FIXED** | PG17: valid enrolled published chapter/test pass; unassigned Science chapter/test, draft Math test, and mismatched `test_id`+`chapter_id` all denied by RLS |

---

## 2. Exact Files Changed

| File | Purpose |
|---|---|
| `supabase/migrations/0014_security_and_rls_hardening.sql` | Remediated **F-01, F-02, F-03, F-04, F-05, F-07, F-08** (remains **unapplied**) |
| `apps/backend/app/services/storage_service.py` | Added `validate_chapter_storage_path()` (**F-06**) |
| `apps/backend/app/services/academic_service.py` | Enforced `chapter.is_active` in `verify_teacher_can_access_chapter()` & `create_material_teacher()`, and `validate_chapter_storage_path()` in `create_material_teacher()` & `update_material_teacher()` (**F-06**) |
| `apps/backend/tests/test_phase18a_migration_0014_static.py` | Added static assertions for **F-01, F-02, F-03, F-04, F-05, F-07, F-08** (and added `ai_messages_student_read` to renamed-policy idempotency allowlist) |
| `apps/backend/tests/test_phase29c_material_security.py` | New backend regression test suite for **F-06** (mocked `httpx`, zero Gemini/live calls) |
| `docs/PHASE_29C_SECURITY_REMEDIATION_REPORT.md` | This report |

Migrations `0001`–`0013` remain completely untouched.

---

## 3. SQL Changes & Rationale (`0014_security_and_rls_hardening.sql`)

1. **F-01 — `learning_materials_read_scoped`:** Changed `c.id = chapter_id` → `c.id = learning_materials.chapter_id` and bare `is_published = TRUE` → `learning_materials.is_published = TRUE`. Eliminates PostgreSQL inner-table column shadowing (`chapters.is_published`) that leaked unpublished material metadata to students and parents.
2. **F-02 — `ai_messages_student_read`:** Added `DROP POLICY IF EXISTS ai_messages_student_read ON public.ai_doubt_messages;` directly before `CREATE POLICY ai_messages_student_read`. Verified every `CREATE POLICY` in `0014` now has a matching preceding `DROP POLICY IF EXISTS`.
3. **F-03 — Existing & Default Privileges (`§7`):**
   - Added `REVOKE INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon;`.
   - Kept `REVOKE TRUNCATE, TRIGGER, REFERENCES ON ALL TABLES IN SCHEMA public FROM authenticated;`.
   - Replaced `ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM authenticated;` with:
     ```sql
     ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
         REVOKE SELECT, INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES ON TABLES FROM PUBLIC, anon, authenticated;
     ```
   - Split `topic_doubt_messages` revoke to `REVOKE INSERT, UPDATE, DELETE ON public.topic_doubt_messages FROM PUBLIC, anon;` and `REVOKE UPDATE, DELETE ON public.topic_doubt_messages FROM authenticated;`.
   - `service_role` and `postgres` table-owner privileges remain untouched.
4. **F-04 — `storage.objects` `UPDATE` policy:** Added ownership predicate to both `USING` and `WITH CHECK` for the teacher branch:
   - If a matching `public.learning_materials` row exists (`lm.storage_path = storage.objects.name`), require `lm.uploaded_by = auth.uid()`.
   - Otherwise (no DB row yet / orphan object), require `storage.objects.owner = auth.uid()`.
   - Prevents co-teachers in the same subject from overwriting each other's DB-backed or orphan objects, or renaming their own object onto another teacher's DB-backed path, while preserving admin access and cross-subject/inactive-chapter blocks.
5. **F-05 — `notifications` policies:** Updated `notifications_owner_select` and `notifications_owner_mark_read` (`USING` and `WITH CHECK`) to require `public.is_admin() OR (recipient_user_id = auth.uid() AND public.current_app_role() IS NOT NULL)`. Because `current_app_role()` returns `NULL` for deactivated users (`users.is_active = FALSE`), inactive users immediately lose notification read and mark-read access via PostgREST.
6. **F-07 — `doubts_student_insert_own`:** Added `origin_type = 'direct'`, `assigned_teacher_id IS NULL`, `escalated_at IS NULL`, and `student_read_at IS NULL`. FastAPI (`postgres`/`BYPASSRLS`) AI escalations remain unaffected.
7. **F-08 — `test_attempts_student_insert`:** Added nullable-safe enrollment checks:
   - When `chapter_id IS NOT NULL`: requires `ch.is_published = TRUE`, `ch.is_active = TRUE`, and `public.is_student_enrolled_in_subject(ch.subject_id)`.
   - When `test_id IS NOT NULL`: requires `t.status = 'published'`, `public.is_student_enrolled_in_subject(t.subject_id)`, and consistency with `chapter_id` when both are non-null (`t.chapter_id IS NULL OR t.chapter_id = test_attempts.chapter_id`).

---

## 4. Backend Changes & Rationale (F-06)

- **`apps/backend/app/services/storage_service.py`:** Added `validate_chapter_storage_path(chapter_id, storage_path)`:
  - Allows `None` (preserves `note`/`video_link` materials without file storage).
  - Rejects empty/whitespace strings, surrounding whitespace, backslashes, NUL bytes, URL schemes (`://`), leading/trailing `/`, URL-encoded characters (`unquote` + `%` check to block `%2e%2e` and double-encoding `%252e`), `.` / `..` / empty segments, any prefix other than `f"{chapter_id}"`, and unsafe filename characters outside `[A-Za-z0-9._-]`.
- **`apps/backend/app/services/academic_service.py`:**
  - `verify_teacher_can_access_chapter`: rejects `not chapter.is_active` with HTTP `404` (aligns `/teacher/materials/upload` with `0014` Storage policy).
  - `create_material_teacher`: rejects `not chapter.is_active` with HTTP `404`, and validates `storage_path` via `validate_chapter_storage_path(chapter.id, ...)`.
  - `update_material_teacher`: when `storage_path` is present in `PATCH` payload (`exclude_unset=True`), validates it via `validate_chapter_storage_path(obj.chapter_id, ...)`.
- Preserves existing `upload_material_bytes()` (`{chapter_id}/{uuid}{ext}`), `create_signed_material_url()` (`expiresIn=3600`), and `POST /teacher/materials/upload` flows.

---

## 5. Before / After RLS & Storage Test Results (Local PG17)

| Test Suite | Phase 29B (Before) | **Phase 29C (After)** |
|---|---|---|
| Four-role RLS & Storage matrix total | `105/111` passed (`6` failed) | **`127/127` passed (`0` failed)** |
| F-01: Student/Parent blocked from unpublished `learning_materials` | **FAIL** (`count=1`) | **PASS** (`count=0`) |
| F-01: Student/Parent read published active `learning_materials` | PASS (`count=1`) | **PASS** (`count=1`) |
| F-02: Migration `0014` 2nd-pass idempotency | **FAIL** (duplicate policy error) | **PASS** (exit code `0`) |
| F-03: `anon` `INSERT` on `topic_doubt_messages` | Privilege left open | **PASS** (`permission denied`) |
| F-04: Co-teacher overwrites peer's DB-backed object | **FAIL** (`1 row(s)`) | **PASS** (`0 row(s)`) |
| F-04: Co-teacher overwrites peer's orphan object | *(untested)* | **PASS** (`0 row(s)`) |
| F-04: Teacher renames own file onto peer's DB-backed path | *(untested)* | **PASS** (RLS error) |
| F-04: Math 1 & Math 2 update own DB-backed objects | *(Math 1 only)* | **PASS** (both `ALLOW`) |
| F-05: Inactive student reads own notifications | **FAIL** (`count=1`) | **PASS** (`count=0`) |
| F-05: Inactive student marks own notification read | *(untested)* | **PASS** (`0 row(s)`) |
| F-07: Student spoofs `origin_type`, `assigned_teacher_id`, `escalated_at`, `student_read_at` | **FAIL** (`ALLOW`) | **PASS** (all `4` denied) |
| F-08: Student inserts attempt for unassigned chapter/test, draft test, or mismatched test+chapter | **FAIL** (`ALLOW`) | **PASS** (all `4` denied; valid published test `ALLOW`) |
| Storage assertions (original 17 + 6 new F-04/admin cases) | `16/17` passed | **`23/23` passed (`0` failed)** |
| `BEGIN ... ROLLBACK` transaction safety | PASS | **PASS** (`post-ROLLBACK helper count=0`) |
| Notification trigger ordering (`is_read`\|`updated_at_advanced`) | `true\|true` | **`true\|true`** |

**Compiled PG17 `pg_policies` inspection (verified verbatim):**
- `learning_materials_read_scoped`: `(is_admin() OR (EXISTS ( SELECT 1 FROM chapters c WHERE ((c.id = learning_materials.chapter_id) AND (... OR ((learning_materials.is_published = true) AND (c.is_published = true) AND (c.is_active = true) AND (...)))))))`
- `notifications_owner_select`: `(is_admin() OR ((recipient_user_id = auth.uid()) AND (current_app_role() IS NOT NULL)))`
- `notifications_owner_mark_read`: identical `USING` and `WITH CHECK` with `current_app_role() IS NOT NULL`
- `storage.objects` `UPDATE`: identical `USING` and `WITH CHECK` requiring `c.is_active = true`, `is_teacher_assigned_to_subject(c.subject_id)`, and `(lm.uploaded_by = auth.uid()) OR (owner = auth.uid() AND NOT EXISTS lm)`
- Duplicate indexes: `(NONE)`; tables missing RLS: `(NONE)`; active `public` policies: `69`

---

## 6. ACL & Default Privilege Comparison (Supabase-like Baseline)

| Check | Phase 29B Post-`0014` | **Phase 29C Post-`0014`** |
|---|---|---|
| `anon` write privileges on existing 35 tables | `INSERT, UPDATE, DELETE` on 25 tables + `INSERT` on `topic_doubt_messages` | **`(NONE)`** |
| `authenticated` `TRUNCATE, TRIGGER, REFERENCES` on existing 35 tables | `(NONE)` | **`(NONE)`** |
| `topic_doubt_messages` effective grants | `anon:INSERT,SELECT` / `authenticated:INSERT,SELECT` | **`anon:SELECT`** / **`authenticated:INSERT,SELECT`** / **`service_role:ALL`** |
| Future table probe (`postgres` owner) | `anon:arwdDxt`, `authenticated:Dxt` | **`(NONE)`** |
| Future table probe (`supabase_admin_sim` owner) | *(untested)* | **`anon:arwdDxt`, `authenticated:arwdDxt`** *(expected — separate role!)* |

> **Important Hosted-Supabase Caveat:** PostgreSQL `ALTER DEFAULT PRIVILEGES FOR ROLE postgres` **cannot** alter default ACL rows owned by a different role (such as `supabase_admin`). The PG17 `supabase_admin_sim` probe explicitly confirmed this. Before applying `0014` on staging, run a read-only `SELECT` on `pg_default_acl` to verify whether `supabase_admin` owns any `public` table defaults in your hosted project.

---

## 7. Idempotency & Transaction Safety Verification

- **Dry-run rollback:** `BEGIN; <0014> ROLLBACK;` succeeded with `0` errors; post-rollback `is_teacher_of_student_subject` count = `0`.
- **Two consecutive full executions:** Pass 1 exited `0`; Pass 2 exited `0` (zero duplicate-policy or privilege errors).
- **Triggers intact:** `topic_doubts` fires `trg_guard_topic_doubts_student_update -> trg_topic_doubts_updated_at`; `notifications` fires `trg_guard_notifications_recipient_update -> trg_notifications_updated_at`.

---

## 8. Full Regression Results

| Check | Command | Result |
|---|---|---|
| **Backend `pytest` (Phases 1–28 + 18A static + 29C F-06)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`42 passed, 5 benign warnings, 0 failed`** (`36.07s`) |
| **FastAPI RBAC AST scan** | `rbac_ast_scan.py` | **`117/117` guarded** (`1` public `GET /api/v1/health`, **`0` unguarded**) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `17.31s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **Disposable PG17 suite** | `pg17_rls_verify_29c.py` | **`127/127` passed, `0` failed**; idempotency & rollback passed |

*(Note: The 5 pytest warnings are pre-existing benign `StarletteDeprecationWarning` and `PytestCollectionWarning` for ORM classes named `Test`/`TestQuestion`. An initial run failed on 2 test-setup typos — missing `ai_messages_student_read` in the static test's allowlist and missing `iss` claim in the new test's HS256 JWT helper — both fixed and re-run cleanly to 42/42.)*

---

## 9. Remaining Risks & Limitations

- **Hosted Supabase verification pending:** Local PG17 simulates `auth.uid()` and `storage.objects`; actual hosted PostgREST role binding, `supabase_admin`-owned `pg_default_acl` rows, and Storage HTTP API behavior (`storage.objects.owner` `uuid` vs `owner_id` `text`) must be checked read-only before and verified immediately after staging deployment.
- **Pre-existing `0002`/`0004` policies outside `0014`:** `tests`, `test_questions`, `questions`, `question_options`, `attendance`, `teacher_feedback`, `teacher_interventions`, `subjects_read_auth`, and `assignments_scoped_write` were not modified.
- **Helper `EXECUTE` for `anon`/`PUBLIC` (F-10, INFO):** Security-definer helpers return `false` when `auth.uid()` is NULL and trigger functions cannot be invoked directly; left unchanged to stay minimal.
- **Signed URL TTL (F-11, INFO):** 3600s signed URLs minted via `service_role` remain valid until expiry even if a material is unpublished or user deactivated.
- **Backend `update_material_teacher` on inactive chapters:** Not restricted so teachers can still unpublish/correct titles on archived chapters; `storage_path` validation IS enforced on any `PATCH` touching `storage_path`.

---

## 10. Explicit Live-Deployment Prerequisites

Before requesting approval to apply `0014` to staging:
1. Run read-only preflight on staging Supabase: inspect `pg_default_acl` (both `postgres` and `supabase_admin`), confirm `storage.objects.owner` column type is `uuid`, and save an offline snapshot of current `pg_proc`, `pg_policies`, `pg_trigger`, `information_schema.role_table_grants`, and `pg_default_acl`.
2. Verify execution role in staging Supabase SQL Editor is the owner of `public` tables and `storage.objects` policies (`postgres`).
3. Apply `0014` inside a single atomic transaction (`BEGIN; ... COMMIT;`) **only after explicit user approval**.
4. Immediately run live multi-role PostgREST + Storage smoke tests (including checking `anon` cannot write `topic_doubt_messages`, Student/Parent cannot read unpublished `learning_materials`, and co-teachers cannot overwrite each other's Storage files).

---

## Final Decision

**READY FOR FURTHER STAGING REVIEW**

*All Phase 29B findings (`F-01` through `F-08`) are remediated locally and verified on disposable PostgreSQL 17 (`127/127` passed, 2-pass idempotency passed) and full backend/frontend regressions (`42/42` pytest, Admin build, Mobile typecheck, Expo Android export). Ready for preflight review ahead of an explicitly approved staging deployment.*

---

## Explicit Compliance Confirmation

- **Migration `0014` was NOT applied to live Supabase:** Confirmed (local edits only).
- **No live database writes occurred:** Confirmed (zero connections made to live Supabase).
- **No live policies or privileges were changed:** Confirmed.
- **No Gemini calls occurred:** Confirmed (all tests used mocks/local fixtures).
- **No secrets were exposed:** Confirmed.
- **No Git operations or deployment occurred:** Confirmed.
- **Disposable PostgreSQL 17 stopped & temporary databases removed:** Confirmed (`pg_ctl: no server running`, `perc_test_29c` and `supabase_admin_sim` dropped).
