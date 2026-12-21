# PERC — Phase 18A: Migration 0014 Security Review

**Review Date:** 2026-12-18  
**Target File Reviewed:** `supabase/migrations/0014_security_and_rls_hardening.sql` (411 lines)  
**Database Status:** Prepared locally **only — NOT applied** to Supabase PostgreSQL. Migrations `0001`–`0013` remain untouched.

---

## 1. Executive Summary

`0014_security_and_rls_hardening.sql` is a non-destructive, idempotent defense-in-depth hardening migration closing PostgREST/Storage RLS and SQL table-grant gaps identified during Phase 17 across `0002`–`0013`.

Because:
1. FastAPI connects to Supabase PostgreSQL via the pooler user `postgres` (`rolbypassrls = True`, `auth.uid() IS NULL`), and
2. Automated codebase inspection confirms neither Admin Web (`apps/admin/src`) nor Mobile (`apps/mobile/src`) executes any direct `supabase.from(...)`, `supabase.storage`, or `supabase.rpc(...)` calls (all data/file mutations route through FastAPI),

migration `0014` introduces **zero regression or lockout risk** for legitimate Admin, Teacher, Student, or Parent workflows in the application.

However, detailed SQL review identified **several concrete refinements** (column-level `UPDATE` guard on `notifications`, missing `WITH CHECK` & `c.is_active = TRUE` on Storage teacher policies, and revoking `0006`'s lingering `ALTER DEFAULT PRIVILEGES` for future `0015+` tables) that should be added before applying `0014` to Supabase.

**Final Recommendation:** **APPROVE WITH CHANGES**

---

## 2. Review of Every Policy, Function, Trigger & Grant Change in Migration 0014

### Section 1 — Authorization Helper Functions (`0014:8–144`)
- **Targets:** `public.is_student_owner`, `public.is_teacher_of_student`, `public.is_parent_of_student`, `public.is_teacher_assigned_to_subject`, `public.is_student_enrolled_in_subject`, `public.is_parent_linked_to_subject`, plus new `public.is_teacher_of_student_subject`.
- **Vulnerability Addressed:** Helper functions in `0002` and `0004` omitted `users.is_active = TRUE` (and `subjects.is_active = TRUE` for subject helpers), allowing deactivated users holding non-expired JWTs to query scoped tables via PostgREST. `is_teacher_of_student_subject` enables subject-accurate teacher RLS.
- **Roles Affected:** `student`, `teacher`, `parent` (direct PostgREST calls).
- **Legitimate Operations / Lockout Risk:** **Safe.** Active users and active subjects match `AND u.is_active = TRUE` / `AND s.is_active = TRUE`. Wait-free `CREATE OR REPLACE FUNCTION` preserves existing signatures and `SECURITY DEFINER SET search_path = public`. No lockout risk for active users; intentionally blocks deactivated accounts and archived subject enrollments.

### Section 2 — `test_attempts` Student Insert Hardening (`0014:147–161`)
- **Target:** `public.test_attempts` policy `test_attempts_student_insert` (`0002:240–241`).
- **Vulnerability Addressed:** Previously allowed students (`is_student_owner(student_id)`) to insert forged rows directly via PostgREST with `status = 'evaluated'`, `chapter_mastery_pct = 100`, and `chapter_passed = TRUE`, poisoning `recalculate_chapter_mastery_from_attempt()` (`chapter_mastery_service.py`) to unlock locked chapters.
- **Roles Affected:** `student`, `admin`.
- **Legitimate Operations / Lockout Risk:** **Safe.** FastAPI starts/evaluates all attempts via `postgres`. Even if direct PostgREST inserts were ever used for starting an attempt, `status = 'in_progress'`, `total_score = 0`, `accuracy_pct = 0`, `chapter_mastery_pct IS NULL`, `chapter_passed IS NULL`, `submitted_at IS NULL` remain permitted for active students. No Admin/Student lockout risk.

### Section 3 — `ai_doubt_messages` Student Read-Only Policy (`0014:164–172`)
- **Target:** `public.ai_doubt_messages` (`ai_messages_student_own` -> `ai_messages_student_read`).
- **Vulnerability Addressed:** `0008:60–74` granted `FOR ALL`, letting students insert forged `role = 'assistant'`/`'system'` rows, spoof `token_usage` analytics, edit/delete history, or bypass the backend Gemini rate limit via PostgREST.
- **Roles Affected:** `student`, `admin`.
- **Legitimate Operations / Lockout Risk:** **Safe.** FastAPI (`ai_doubt_service.py`) writes student, assistant, and system messages via `postgres`. Both `ai_messages_admin_select` (`0008`) and `ai_messages_student_read` (`0014`) allow Admin and owning active students `SELECT` access cleanly.

### Section 4 — `topic_doubts` & `topic_doubt_messages` Hardening (`0014:175–288`)
- **Targets:**
  - `doubts_student_insert_own` (`0007:40–45`): Enforces `current_app_role() = 'student'`, active student/subject, initial `status = 'open'`, null teacher/resolution/expiry fields, and ownership of `ai_session_id` if provided.
  - `doubts_teacher_read_assigned`, `doubts_teacher_answer_assigned` (`0007:47–54`): Upgraded from `is_teacher_of_student(student_id)` to `is_teacher_of_student_subject(student_id, subject_id)`.
  - `guard_topic_doubts_student_update()` (`0011:57–89`): Trigger now runs whenever `auth.uid() IS NOT NULL AND NOT is_admin() AND NOT is_teacher_of_student_subject(OLD.student_id, OLD.subject_id)` (dropping the `current_app_role() = 'student'` bypass hole and guarding `NEW.created_at` too).
  - `doubt_messages_teacher_read`, `doubt_messages_student_insert`, `doubt_messages_teacher_insert` (`0011:138–169`): Enforces subject-scoped teacher access and prevents PostgREST inserts into `resolved` or `expired_at IS NOT NULL` threads.
- **Vulnerability Addressed:** Cross-subject teacher snooping/answering on doubts, forged pre-resolved doubt inserts, stolen `ai_session_id` linking, deactivated-student trigger bypass (`is_active = FALSE` causing `current_app_role() IS NULL`), and messaging closed/expired threads.
- **Roles Affected:** `student`, `teacher`. (`Admin` read-only monitoring policies `doubts_admin_all` / `doubt_messages_admin_read` remain intact; `Parent` read policy `doubts_parent_read_linked` retains linked access with active-user check).
- **Legitimate Operations / Lockout Risk:** **Safe.** Aligns PostgreSQL RLS 1:1 with Phase 14 & Phase 17 `engagement_service.py`. FastAPI `postgres` connection has `auth.uid() IS NULL`, so trigger never blocks server-side operations. Teachers retain read/reply/resolve access for every `(student_id, subject_id)` actively assigned to them.

### Section 5 — Stale Policy Removal & Scoped Reads (`0014:291–357`)
- **Targets:**
  - `concept_teaching_progress`: Drops `0002` `teaching_progress_read_auth` (`USING (auth.uid() IS NOT NULL)`) and creates `teaching_progress_read_scoped` (`admin`, assigned active teacher, or enrolled student/linked parent for published active chapters).
  - `test_attempt_questions` (`taq_read_scoped`, `0012:173–182`): Replaces unscoped `current_app_role() = 'teacher'` with `is_teacher_of_student(ta.student_id)` and adds `is_parent_of_student(ta.student_id)`.
  - `learning_materials` (`learning_materials_read_scoped`, `0004:113–133`): Adds `AND c.is_active = TRUE` to match Storage `0005` (`0005:39`) and `chapters_read_scoped`.
  - `notifications`: Drops `notifications_owner` (`FOR ALL`, `0002:278–280`), adding `notifications_owner_select` (`FOR SELECT`) and `notifications_owner_mark_read` (`FOR UPDATE`).
- **Vulnerability Addressed:** Eliminates global cross-class read exposure of teacher notes (`concept_teaching_progress`) and student test attempt snapshots (`test_attempt_questions`), blocks deactivated chapter material metadata, and stops users from directly `INSERT`ing/`DELETE`ing their own notifications.
- **Roles Affected:** `student`, `teacher`, `parent`, `admin`.
- **Legitimate Operations / Lockout Risk:** **Safe** (and actually *enables* linked Parent RLS read access on `test_attempt_questions` consistent with `test_attempts` and `student_answers`). Note: `notifications_owner_mark_read` needs a column-guard trigger (see Section 5 below).

### Section 6 — Storage `learning-materials` Teacher Scoping (`0014:360–397`)
- **Targets:** `public.learning_materials(storage_path)` index + `storage.objects` `"Admins and Teachers can upload learning materials"` (`INSERT`) and `"Admins and Teachers can update learning materials"` (`UPDATE`).
- **Vulnerability Addressed:** Unscoped `0003:13–25` allowed any teacher to upload or overwrite objects under any path/subject in `learning-materials`. `0014` restricts teacher writes to `split_part(storage.objects.name, '/', 1) = c.id::text` where `is_teacher_assigned_to_subject(c.subject_id)`.
- **Roles Affected:** `teacher`, `admin`.
- **Legitimate Operations / Lockout Risk:** **Safe.** Confirmed in `apps/backend/app/services/storage_service.py:73` that material uploads use `object_path = f"{chapter_id}/{uuid.uuid4()}{ext}"`, and FastAPI uploads via `service_role` key. Two minor SQL refinements are noted in Section 5 (`c.is_active = TRUE` and `WITH CHECK` on `UPDATE`).

### Section 7 — Least-Privilege Grants Cleanup (`0014:399–411`)
- **Targets:** Revokes `TRUNCATE, TRIGGER, REFERENCES` across `public` tables from `PUBLIC, anon, authenticated`; revokes `INSERT, UPDATE, DELETE` from `PUBLIC, anon, authenticated` on `student_chapter_mastery`, `test_attempt_questions`, `student_question_exposure`, `ai_doubt_messages`; revokes `UPDATE, DELETE` on `topic_doubt_messages`; explicitly re-grants `SELECT` (and `SELECT, INSERT` on `topic_doubt_messages`) to `authenticated`.
- **Vulnerability Addressed:** Cleans up excessive `authenticated` table privileges automatically granted by `0006` `ALTER DEFAULT PRIVILEGES ... TO authenticated` (and `TRUNCATE` which RLS does not govern!).
- **Roles Affected:** `PUBLIC`, `anon`, `authenticated`. (`postgres` table owner and `service_role` retain full privileges.)
- **Legitimate Operations / Lockout Risk:** **Safe.** Verified live in Supabase that all 35 `public` tables are owned by `postgres` (`rolbypassrls = True`).

---

## 3. Verification of Required Security Areas

| Security Area | Status in Migration 0014 | Assessment |
|---|---|---|
| Forged direct `test_attempts` insertion | Mitigated (`test_attempts_student_insert`) | Forces `status = 'in_progress'`, zero scores, null mastery/pass/submitted_at. Minor improvement: constrain `revision_score = 0` & `revision_max_score = 0`. |
| `users.is_active` checks in auth helpers | Mitigated across all 7 helpers | Deactivated students/teachers/parents immediately lose PostgREST access via helpers. |
| `ai_doubt_messages` student `SELECT`-only | Mitigated (`ai_messages_student_read`) | `FOR ALL` removed; `INSERT/UPDATE/DELETE` revoked from `authenticated`. |
| Teacher doubt access scoped by student + subject | Mitigated (`is_teacher_of_student_subject`) | Enforced on `topic_doubts` SELECT/UPDATE, `topic_doubt_messages` SELECT/INSERT, and `guard_topic_doubts_student_update`. |
| Trigger behavior & possible RLS bypass | Mitigated (`guard_topic_doubts_student_update`) | Removed `current_app_role() = 'student'` condition; triggers for any non-admin, non-assigned-teacher authenticated user (`auth.uid() IS NOT NULL`). Runs before `trg_topic_doubts_updated_at` alphabetically (`g` < `t`). |
| Removal of stale `concept_teaching_progress` policy | Mitigated (`teaching_progress_read_auth` dropped) | Replaced with strict subject-scoped `teaching_progress_read_scoped`. |
| Storage teacher path restrictions | Mitigated (`storage.objects` INSERT/UPDATE) | Matches `{chapter_id}/{uuid}.{ext}` naming in `storage_service.py`. Needs `WITH CHECK` on `UPDATE` and `c.is_active = TRUE`. |
| Default privileges & migrations `0011`–`0013` | Partially mitigated | Cleans up `0011`–`0013` explicit table grants, **but does not reset `ALTER DEFAULT PRIVILEGES` from `0006`** for future `0015+` tables. |
| Existing Admin, Teacher, Student, Parent access | Preserved | FastAPI uses `postgres` (`rolbypassrls = True`); no direct frontend `supabase.from/storage/rpc` calls exist. |

---

## 4. Compatibility Review

- **vs. Migrations `0001`–`0013`:** Verified by inspection and automated script (`test_phase18a_migration_0014_static.py`) that every dropped policy exists in `0001`–`0013` and zero destructive DDL (`DROP TABLE`, `DROP COLUMN`, `TRUNCATE`, `DELETE FROM`) is present. No existing migration `0001`–`0013` was modified.
- **vs. SQLAlchemy ORM & FastAPI Services:** Verified `core.py` and service functions (`assessment_service.py`, `chapter_mastery_service.py`, `engagement_service.py`, `ai_doubt_service.py`, `storage_service.py`). All writes executed by FastAPI run as `postgres` (`rolbypassrls = True`, `auth.uid() IS NULL`) or via `supabase_service_role_key` (`storage_service.py`).
- **vs. Admin Web & Mobile Clients:** Static scan of every `.ts`/`.tsx` file under `apps/admin/src` and `apps/mobile/src` confirmed **zero** direct PostgREST queries (`supabase.from(...)`), RPC calls (`supabase.rpc(...)`), or direct Storage calls (`supabase.storage`). Only `supabase.auth.*` is used on clients.
- **Note on Existing Backlog Outside `0014` Scope:** Pre-existing `0002`/`0004` policies on `tests`, `test_questions`, `questions`, `question_options`, `attendance`, `teacher_feedback`, `teacher_interventions`, `subjects_read_auth`, and `assignments_scoped_write` were not modified by `0014` and remain a future RLS backlog item if direct PostgREST access is ever exposed to clients.

---

## 5. Required SQL Corrections Before Applying Migration 0014

Before approving execution of `0014_security_and_rls_hardening.sql`, apply these safe SQL adjustments:

1. **Add `WITH CHECK` & `c.is_active = TRUE` to `storage.objects` policies (`0014:364–397`):**
   - Currently `"Admins and Teachers can update learning materials"` specifies `USING (...)` without `WITH CHECK (...)`, allowing a teacher during `UPDATE` to rename `name` to another chapter's prefix. Add an identical `WITH CHECK (...)` clause, and add `AND c.is_active = TRUE` inside both `INSERT` and `UPDATE` `EXISTS` subqueries.
2. **Add `BEFORE UPDATE` column-guard trigger + `REVOKE INSERT, DELETE` on `public.notifications` (`0014:350–357`):**
   - Currently `notifications_owner_mark_read` lets a recipient modify `title`, `body`, `type`, `payload`, `channel`, or `sent_at` via PostgREST `PATCH`. Add a `guard_notifications_recipient_update()` trigger blocking changes to any column other than `is_read` and `updated_at` when `auth.uid() IS NOT NULL AND NOT public.is_admin()`, and run `REVOKE INSERT, DELETE ON public.notifications FROM PUBLIC, anon, authenticated;`.
3. **Reset `0006` `ALTER DEFAULT PRIVILEGES` for future tables (`0014:400–411`):**
   - Add `ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM authenticated;` so any new tables in `0015+` follow least privilege automatically instead of repeating the `0006` grant leak.
4. **Tighten `test_attempts_student_insert` (`0014:154–160`):**
   - Add `AND revision_score = 0 AND revision_max_score = 0 AND max_score = 0` (matching `TestAttempt` initial fields or restricting `INSERT` to `public.is_admin()`).
5. **Tighten `doubts_student_insert_own` relational integrity (`0014:176–195`):**
   - Add `EXISTS (SELECT 1 FROM public.concepts con JOIN public.chapters ch ON ch.id = con.chapter_id WHERE con.id = concept_id AND ch.id = topic_doubts.chapter_id AND ch.subject_id = topic_doubts.subject_id AND ch.is_published = TRUE AND ch.is_active = TRUE AND con.is_active = TRUE)`.
6. **Optional consistency grant cleanup:**
   - Also revoke `INSERT, UPDATE, DELETE` from `PUBLIC, anon, authenticated` on `public.student_answers`, `public.concept_performance`, `public.revision_schedule`, and `public.weekly_reports` (all backend-owned read-only tables).

---

## 6. Verification Results

- **Migration Integrity:** Verified `git status` / `git diff` confirms migrations `0001`–`0013` are completely unchanged and `0014` was **not** applied to Supabase.
- **Static SQL, Grant, Policy & Frontend Boundary Suite (`apps/backend/tests/test_phase18a_migration_0014_static.py`):**
  - Verified balanced `$$` dollar quotes and parentheses, non-destructive DDL checks, 100% policy-name match against `0001`–`0013`, helper `u.is_active = TRUE` enforcement, student `SELECT`-only on `ai_doubt_messages`, trigger bypass removal, least-privilege revokes/grants on `0011`–`0013` tables, and zero direct client `supabase.from/storage/rpc` usage across Admin and Mobile.
- **Backend Pytest Suite (`.\.venv\Scripts\pytest.exe -v` in `apps/backend`):**
  - **30 passed, 1 warning in 18.67s** (including both new Phase 18A static assertions and all 28 prior tests).
- **Live PostgreSQL Read-Only Metadata Check:** Confirmed `postgres` owns all 35 `public` tables with `rolbypassrls = True`, and all policies targeted by `DROP POLICY IF EXISTS` in `0014` exist cleanly on the live DB.
- **Explicit Limitation:** Authenticated live PostgreSQL RLS / PostgREST execution of `0014` was **not** performed because `0014` has not been applied to Supabase (per strict Phase 18A rules).

---

## 7. Final Recommendation (Phase 18A Baseline)

**Phase 18A Recommendation:** **APPROVE WITH CHANGES** (see **Section 8** below for the Phase 18B corrections implemented locally and updated approval status).

---

## 8. Phase 18B — Migration 0014 Security Corrections Implemented

### 1. Corrections Implemented
All three required Phase 18B SQL corrections plus all three verified optional hardening items (`A`, `B`, `C`) have been implemented locally in `supabase/migrations/0014_security_and_rls_hardening.sql`. Migration `0014` remains **unapplied** to live Supabase pending your explicit execution approval, and migrations `0001`–`0013` remain completely untouched.

### 2. Exact SQL Changes Applied in `0014`
1. **Storage Policies (`storage.objects`):**
   - `"Admins and Teachers can upload learning materials"` (`FOR INSERT`): Added `AND c.is_active = TRUE` inside the teacher `EXISTS` check alongside `split_part(storage.objects.name, '/', 1) = c.id::text` and `public.is_teacher_assigned_to_subject(c.subject_id)`.
   - `"Admins and Teachers can update learning materials"` (`FOR UPDATE`): Added `AND c.is_active = TRUE` to `USING (...)` and added an explicit matching `WITH CHECK (...)` clause preventing object path/prefix reassignment to unrelated or archived chapters.
2. **Notifications Column Guard & Grants (`public.notifications`):**
   - Added `public.guard_notifications_recipient_update()` (`SECURITY DEFINER SET search_path = public`) attached via `trg_guard_notifications_recipient_update BEFORE UPDATE ON public.notifications`.
   - Added `REVOKE INSERT, DELETE ON public.notifications FROM PUBLIC, anon, authenticated;` and `GRANT SELECT, UPDATE ON public.notifications TO authenticated;`.
3. **Future Default Privileges (`ALTER DEFAULT PRIVILEGES`):**
   - Added `ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM authenticated;` immediately after `REVOKE TRUNCATE, TRIGGER, REFERENCES ON ALL TABLES IN SCHEMA public FROM PUBLIC, anon, authenticated;`. Does not alter grants on existing tables; applies strictly to future tables created in `public`.
4. **Optional Hardening Implemented (Verified Safe):**
   - **A (`test_attempts_student_insert`):** Added `AND max_score = 0 AND revision_score = 0 AND revision_max_score = 0`.
   - **B (`doubts_student_insert_own`):** Added relational check requiring `concepts`/`chapters` match (`con.id = topic_doubts.concept_id`, `ch.id = topic_doubts.chapter_id`, `ch.subject_id = topic_doubts.subject_id`, `ch.is_published = TRUE`, `ch.is_active = TRUE`, `con.is_active = TRUE`, `con.syllabus_status <> 'archived'`).
   - **C (Read-Only Student/Report Tables):** Added `REVOKE INSERT, UPDATE, DELETE ... FROM PUBLIC, anon, authenticated;` and explicit `GRANT SELECT ... TO authenticated;` on `student_answers`, `concept_performance`, `revision_schedule`, and `weekly_reports`.

### 3. Notification Trigger Behavior (`guard_notifications_recipient_update`)
- Runs `BEFORE UPDATE` on `public.notifications`. Trigger name `trg_guard_notifications_recipient_update` executes alphabetically before `trg_notifications_updated_at` (`0001`).
- **Trusted Backend & Admin Bypass:** FastAPI connects as `postgres` (`auth.uid() IS NULL`), and Admin calls satisfy `public.is_admin() = TRUE` — both pass unobstructed.
- **Recipient Protection:** When `auth.uid() IS NOT NULL AND NOT public.is_admin()`, the trigger raises an exception (`'Recipients may only update notification read status.'`) if any protected column (`id`, `recipient_user_id`, `type`, `title`, `body`, `payload`, `channel`, `sent_at`, `created_at`, `updated_at`) differs from `OLD`, permitting updates strictly to `is_read` (after which `trg_notifications_updated_at` safely sets `updated_at = NOW()`).

### 4. Optional Hardening Decisions
- **Option A (`test_attempts_student_insert`):** **Implemented.** Confirmed all legitimate `TestAttempt` inserts happen in FastAPI (`assessment_service.py`) under `postgres`. Blocking forged `max_score`, `revision_score`, and `revision_max_score` via PostgREST breaks zero workflows.
- **Option B (`doubts_student_insert_own`):** **Implemented.** Directly mirrors `engagement_service.create_student_doubt` validation (`Concept.is_active`, `syllabus_status != 'archived'`, published/active `Chapter` belonging to `subject_id`), allowing `enrichment` topics while blocking archived/mismatched tampering.
- **Option C (Client write revokes on `student_answers`, `concept_performance`, `revision_schedule`, `weekly_reports`):** **Implemented.** All 4 tables already have `SELECT`-only RLS policies in `0002`, so revoking unused table-level `INSERT, UPDATE, DELETE` grants introduces zero behavioral risk.

### 5. Tests Executed & Exact Results
- **Updated Test File:** `apps/backend/tests/test_phase18a_migration_0014_static.py` expanded to assert `c.is_active = TRUE` and `UPDATE WITH CHECK` on `storage.objects`, `guard_notifications_recipient_update` protected columns & `notifications` grants/revokes, `ALTER DEFAULT PRIVILEGES ... REVOKE ... FROM authenticated`, `test_attempts` zero-score checks, `topic_doubts` chapter/concept consistency, and `student_answers`/`concept_performance`/`revision_schedule`/`weekly_reports` least-privilege grants.
- **Backend Pytest Suite (`.\.venv\Scripts\pytest.exe -v` in `C:\Client\PERC\apps\backend`):** **30 passed, 1 warning in 28.73s** (exit code `0`).
- **Scope Note:** Static SQL and Python unit/integration assertions do **not** constitute live PostgreSQL RLS verification (`0014` was not applied to Supabase).

### 6. Files Modified in Phase 18B
- `supabase/migrations/0014_security_and_rls_hardening.sql`
- `apps/backend/tests/test_phase18a_migration_0014_static.py`
- `docs/PHASE_18A_MIGRATION_0014_REVIEW.md`
- Migrations `0001`–`0013` remain completely unchanged.

### 7. Remaining Risks (External to Migration 0014)
- Pre-existing `0002`/`0004` unscoped staff/teacher policies (`tests_read_auth`, `tests_staff_write`, `test_questions_staff`, `questions_staff_all`, `question_options_staff_all`, `attendance_teacher_write`, `teacher_feedback_staff_write`, `interventions_staff`, `subjects_read_auth`, `assignments_scoped_write`) and `doubts_teacher_answer_assigned` column immutability remain outside `0014` scope.
- Live authenticated PostgREST/Storage RLS smoke tests against Supabase remain required immediately after applying `0014`.

### 8. Phase 18B Readiness Decision
**Migration 0014 Status: APPROVED — READY FOR EXPLICIT PRODUCTION/STAGING APPLICATION APPROVAL**
All Phase 18A required SQL corrections and safe optional hardenings are complete and verified locally. Ready to apply upon your explicit command, followed by live multi-role RLS smoke verification.

---

## 9. Phase 18C — Final Migration 0014 Security Validation

### 1. Notification Privileges Hardened (`0014:466–468`)
- Replaced `REVOKE INSERT, DELETE ON public.notifications FROM PUBLIC, anon, authenticated;` with:
  - `REVOKE INSERT, UPDATE, DELETE ON public.notifications FROM PUBLIC, anon;`
  - `REVOKE INSERT, DELETE ON public.notifications FROM authenticated;`
  - `GRANT SELECT, UPDATE ON public.notifications TO authenticated;`
- **Effective Intent Verified:** `PUBLIC` and `anon` hold zero write privileges on `public.notifications`; `authenticated` holds `SELECT` and `UPDATE` only (constrained by `notifications_owner_select`, `notifications_owner_mark_read`, and `trg_guard_notifications_recipient_update`); Admin (`public.is_admin()`) and FastAPI (`postgres`, `rolbypassrls = True`) retain full existing capabilities.

### 2. Notification Trigger Column Completeness
- Inspected `public.notifications` across `0001_initial_schema.sql:333–345` (`0002`–`0013` add no extra columns) and `Notification` in `apps/backend/app/models/core.py:431–443`:
  - Total columns (11): `id`, `recipient_user_id`, `type`, `title`, `body`, `payload`, `channel`, `is_read`, `sent_at`, `created_at`, `updated_at`.
  - `guard_notifications_recipient_update()` (`0014:375–398`) explicitly guards all **10 non-`is_read` columns** when `auth.uid() IS NOT NULL AND NOT public.is_admin()`.
  - Trigger ordering: `trg_guard_notifications_recipient_update` runs alphabetically before `trg_notifications_updated_at`, so recipients can update `is_read`, cannot spoof `updated_at` or content/ownership, and `trg_notifications_updated_at` cleanly stamps `NOW()`. Admin (`is_admin()`) and FastAPI (`auth.uid() IS NULL`) remain unobstructed.

### 3. Doubt Creation Compatibility (`topic_doubts.concept_id`)
- Inspected `0007_topic_doubts.sql:11` (`concept_id UUID NOT NULL REFERENCES public.concepts(id)`), `TopicDoubt` in `apps/backend/app/models/core.py:506` (`nullable=False`), `TopicDoubtCreateIn` in `apps/backend/app/schemas/engagement.py:203` (`concept_id: uuid.UUID` required), `engagement_service.create_student_doubt`, and `ai_doubt_service.escalate_session_to_teacher` (which resolves a required published active `concept_id` or returns HTTP 400).
- **Finding:** Chapter-level doubts with `NULL concept_id` are **not supported** by the database schema, ORM, API schemas, or backend services. Keeping `con.id = topic_doubts.concept_id` in `doubts_student_insert_own` is required and exact.

### 4. Final SQL Validation & Test Results
- **Migration History & Syntax:** Migrations `0001`–`0013` are untouched; `0014` contains zero destructive DDL (`DROP TABLE`/`DROP COLUMN`/`TRUNCATE`/`DELETE FROM`), balanced parentheses and `$$` dollar quotes, valid prior policy references, and `ALTER DEFAULT PRIVILEGES` targeting the migration owner (`postgres`).
- **Updated Static Assertions:** `apps/backend/tests/test_phase18a_migration_0014_static.py` verifies all 10 guarded `Notification` columns (including `id`), explicit `REVOKE INSERT, UPDATE, DELETE ON public.notifications FROM PUBLIC, anon;`, and `REVOKE INSERT, DELETE ON public.notifications FROM authenticated;`.
- **Backend Pytest Suite (`.\.venv\Scripts\pytest.exe -v` in `C:\Client\PERC\apps\backend`):** **30 passed, 1 warning in 26.78s** (exit code `0`; no real Gemini calls made; static checks do not constitute live PostgreSQL RLS verification).

### 5. Remaining Limitations & Final Phase 18C Recommendation
- **Remaining Limitations:** Live Supabase PostgreSQL RLS & Storage testing of `0014` cannot be completed until `0014` is explicitly approved and executed on Supabase; pre-existing unscoped `0002`/`0004` staff write policies (`tests`, `attendance`, `teacher_feedback`, `teacher_interventions`, `assignments`) remain outside `0014` scope.
- **Final Recommendation:** **APPROVED FOR EXECUTION (Awaiting Explicit Approval)** — `supabase/migrations/0014_security_and_rls_hardening.sql` is validated and ready to apply when authorized.
