# PERC — Phase 29B: Migration 0014 Deployment Readiness & Security Regression Testing

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Target Migration:** `supabase/migrations/0014_security_and_rls_hardening.sql` (488 lines, **unapplied**)  
**Mode:** STRICTLY READ-ONLY FOR LIVE SUPABASE  
**Database Test Environment:** Disposable, isolated local **PostgreSQL 17** cluster (`127.0.0.1:55432`, deleted/stopped after testing) with Supabase-compatible `auth`, `storage`, `anon`, `authenticated`, and `service_role` scaffolding  
**Final Decision:** **NOT READY**

> **Important Note on Live vs. Local Testing:** Migration `0014` was **never** executed against live Supabase. All SQL execution, role-switching, RLS, trigger, privilege, idempotency, and Storage-policy tests ran against a disposable local PostgreSQL 17 cluster with simulated `auth.uid()` and `storage.objects`. Live hosted Supabase behavior (PostgREST role binding, `supabase_admin` default ACLs, Storage HTTP API, and signed URL issuance) has **not** yet been exercised with migration `0014`.

---

## 1. Executive Summary

Using real **PostgreSQL 17** locally instead of static regex checks uncovered **two HIGH-severity defects** inside `0014_security_and_rls_hardening.sql` that were missed by prior static audits (Phases 18A–18C and 29A), plus **four MEDIUM-severity gaps** (three in `0014`/RLS/Storage and one pair of backend defense-in-depth gaps in FastAPI):

| Severity | ID | Finding | Evidence |
|---|---|---|---|
| **HIGH** | **F-01** | **Unqualified `is_published` column shadowing in `learning_materials_read_scoped` (`0014:353`, inherited from `0004:125`)** — Inside `EXISTS (SELECT 1 FROM public.chapters c ...)`, bare `is_published = TRUE` resolves to `c.is_published = TRUE`, **not** `learning_materials.is_published = TRUE`. Students and parents can read **unpublished** material metadata (`title`, `content_body`, `storage_path`) on published active chapters via direct PostgREST. | PG17 `pg_policies.qual` compiled to `(c.is_published = true) AND (c.is_published = true) AND (c.is_active = true)`; Student A & Parent A both saw `count=1` (expected `0`) for `mat_math_unpub`. *(Actual Storage file download remains blocked by `0005`'s qualified `lm.is_published = TRUE`.)* |
| **HIGH** | **F-02** | **Migration `0014` is NOT idempotent (`0014:167–168`)** — Missing `DROP POLICY IF EXISTS ai_messages_student_read ON public.ai_doubt_messages;` before `CREATE POLICY ai_messages_student_read`, contradicting the migration header comment claiming idempotency. | PG17 2nd pass crashed with `ERROR: policy "ai_messages_student_read" for table "ai_doubt_messages" already exists`. |
| **MEDIUM** | **F-03** | **Incomplete `ALTER DEFAULT PRIVILEGES` and lingering `anon` privileges under Supabase-like ACLs (`0014:463–488`)** — `0014` only revokes `SELECT, INSERT, UPDATE, DELETE` from `authenticated` (not `TRUNCATE, TRIGGER, REFERENCES` and not `anon`/`PUBLIC`, and omits `FOR ROLE postgres`). Under Supabase-like pre-existing ACLs, future tables (`0015+`) still inherit all 7 privileges for `anon` and `Dxt` (`TRUNCATE, TRIGGER, REFERENCES`) for `authenticated`. Existing tables also retain `anon` `INSERT/UPDATE/DELETE` on 25 tables and `INSERT` on `topic_doubt_messages` (RLS blocks rows, so defense-in-depth). | PG17 future-table probe post-`0014`: `anon:DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE; authenticated:REFERENCES,TRIGGER,TRUNCATE` (vs. `(NONE)` on a pure-repo baseline without pre-0001 Supabase ACLs). |
| **MEDIUM** | **F-04** | **`storage.objects` `UPDATE` allows co-teacher overwrite within the SAME active assigned chapter (`0014:429–460`)** — Cross-subject and inactive-chapter writes/renames are blocked, but if two active teachers share the same subject, Teacher B can overwrite Teacher A's Storage object (`metadata`/`name` within that chapter), whereas `public.learning_materials` (`0004:138–152`) blocks Teacher B via `uploaded_by = auth.uid()`. | PG17: Co-teacher Math 2 `UPDATE` on Math 1's DB row affected `0 row(s)`, but `UPDATE` on Math 1's `storage.objects` row affected `1 row(s)`. |
| **MEDIUM** | **F-05** | **`notifications_owner_select` / `notifications_owner_mark_read` do not enforce `users.is_active = TRUE` (`0014:366–373`)** — Deactivated users holding valid non-expired JWTs can still read and mark-read their own notifications via direct PostgREST. | PG17: Inactive student read `count=1` (expected `0`) from `public.notifications`. |
| **MEDIUM** | **F-06** | **Backend `learning_materials` API gaps (outside `0014`, discovered during compatibility audit)** — (a) `verify_teacher_can_access_chapter` (`academic_service.py:1125–1130`) and `create_material_teacher` (`academic_service.py:830–845`) do not check `chapter.is_active = TRUE`; (b) `POST /teacher/materials` and `PATCH /teacher/materials/{material_id}` accept arbitrary `storage_path` strings without verifying the `{chapter_id}/` prefix (important because signed URLs are minted via `service_role`). | Static inspection of `teacher_academic.py:56–97`, `academic_service.py:830–860,1125–1130`, and `storage_service.py:15–46`. |
| **LOW** | **F-07** | **`doubts_student_insert_own` omits constraints on `origin_type`, `assigned_teacher_id`, `escalated_at`, `student_read_at` (`0014:179–210`)** — Direct PostgREST inserts can spoof escalation metadata. | PG17: Student A inserted a row with `origin_type='ai_escalation'`, `assigned_teacher_id=tp_sci`, `escalated_at=NOW()`. |
| **LOW** | **F-08** | **`test_attempts_student_insert` omits enrollment check on `chapter_id`/`test_id` (`0014:147–164`)** — Student B (Math only) can insert a zero-score `in_progress` attempt referencing Science `ch_sci_pub` (cannot evaluate/update it). | PG17: `ALLOW` for unassigned `ch_sci_pub`. |
| **INFO** | **F-09** | **`notifications` `INSERT`/`DELETE` and `topic_doubt_messages` `DELETE` are revoked from `authenticated` (including Admin JWT via PostgREST)** — Expected least-privilege behavior; FastAPI (`postgres` / `service_role`) is unaffected. | PG17: `permission denied for table notifications` / `topic_doubt_messages` for Admin JWT on `authenticated`; `service_role` succeeded. |
| **INFO** | **F-10** | **All 11 helper/trigger functions have `EXECUTE` granted to `anon`/`PUBLIC`** — Security-definer helpers return `false` when `auth.uid()` is NULL and PostgreSQL blocks direct calls to trigger functions; non-exploitable, but defense-in-depth `REVOKE EXECUTE ... FROM PUBLIC, anon` can be considered later. | PG17 catalog check: `anon_exec=true` on all 11 functions. |
| **INFO** | **F-11** | **Signed URL TTL behavior** — `storage_service.create_signed_material_url()` requests 3600s (1-hour) signed URLs using `service_role`. Once minted, a signed URL remains readable until expiration even if the material is unpublished or user deactivated. | Static inspection of `storage_service.py:15–46`. |
| **INFO** | **F-12** | **Existing backend, frontend, and static checks are healthy** — 41/41 pytest passed, 117/117 non-health API routes guarded (`GET /api/v1/health` public), Admin build passed, Mobile typecheck & Expo Android export passed, zero duplicate indexes, and `0014` is transaction-safe (`BEGIN ... ROLLBACK` clean). | Executed in this phase (Section 9). |

**Bottom Line:** `0014` is **NOT READY** for staging deployment until **F-01** and **F-02** are fixed (and ideally **F-03**, **F-04**, **F-05** are addressed in the same revision), followed by re-running the isolated PG17 verification harness. FastAPI itself remains unaffected by `0014` and passes all 41 automated tests.

---

## 2. Migration Dependency Audit (`0001`–`0014`)

Verified full execution order `0001` → `0013` → `0014` on disposable local PostgreSQL 17 (`ON_ERROR_STOP=1`):

1. **Execution Order & Prior Dependencies:**
   - Migrations `0001`–`0013` applied sequentially with zero errors, creating **35 `public` tables**, **35/35 RLS enabled**, and **68 active `public` policies** (exact match with Phase 29A live metadata!).
   - Every table, column, trigger, and policy referenced by `0014` exists in `0001`–`0013`:
     - Helper replacements: `is_student_owner`, `is_teacher_of_student`, `is_parent_of_student` (`0002`); `is_teacher_assigned_to_subject`, `is_student_enrolled_in_subject`, `is_parent_linked_to_subject` (`0004`). New: `is_teacher_of_student_subject` (`0014`).
     - Trigger function replacement: `guard_topic_doubts_student_update()` (`0009`/`0011`). New trigger + function: `guard_notifications_recipient_update()` / `trg_guard_notifications_recipient_update` (`0014`).
     - `DROP POLICY IF EXISTS` targets exist in `0001`–`0013` for all prior policies.
   - **Defect (F-02):** `ai_messages_student_read` (`0014:168`) has **no** preceding `DROP POLICY IF EXISTS ai_messages_student_read ON public.ai_doubt_messages;`. Every other `CREATE POLICY` in `0014` (25 other `CREATE` statements total: 26 `CREATE`, 18 `DROP`, 12 `REVOKE`, 1 `ALTER`, 10 `GRANT`) is paired correctly.
2. **Existing Indexes & Duplicate-Index Risk:**
   - PG17 duplicate-index scan (comparing normalized `pg_indexes.indexdef` across all `public` tables) returned **`(none)`** both pre-`0014` and post-`0014`.
   - New index `idx_learning_materials_storage_path` (`0014:406–407`) on `public.learning_materials(storage_path)` directly optimizes `0005` Storage `SELECT` lookups (`lm.storage_path = storage.objects.name`) with no overlap.
3. **Foreign Keys & Nullable-Column Assumptions (PG17 Verified):**
   - `test_attempts`: `status` (`NOT NULL`, default `'in_progress'`), `total_score`/`max_score`/`accuracy_pct`/`revision_score`/`revision_max_score` (`NOT NULL`, default `0`/`0.0`), `chapter_mastery_pct`/`chapter_passed`/`submitted_at`/`chapter_id`/`test_id` (`NULL` allowed). All `IS NULL` / `= 0` checks in `0014:153–162` match schema types and defaults.
   - `topic_doubts`: `student_id`, `subject_id`, `chapter_id`, `concept_id` are all `NOT NULL` (so `con.id = topic_doubts.concept_id` never silently drops valid chapter-level doubts). Optional columns (`teacher_answer`, `answered_by_teacher_id`, `answered_at`, `resolved_at`, `resolved_by_user_id`, `expired_at`, `ai_session_id`, `assigned_teacher_id`, `escalated_at`, `student_read_at`) are nullable.
   - `notifications`: All 11 columns verified against `0001_initial_schema.sql` and PG17 `information_schema.columns`. `guard_notifications_recipient_update()` guards all 10 non-`is_read` columns.
   - `ON DELETE` rules: `student_answers`, `test_attempts.student_id`, `learning_materials.chapter_id`, `learning_materials.uploaded_by`, `topic_doubt_messages.sender_user_id`, `test_attempt_questions.question_id` use `RESTRICT`; `topic_doubts` FKs to `students`/`subjects`/`chapters`/`concepts` use `CASCADE` (historical note outside `0014` scope).
4. **Non-Destructive DDL Check:** Zero `DROP TABLE`, `DROP COLUMN`, `TRUNCATE`, or `DELETE FROM` statements in `0014`.
5. **Transaction Safety & Idempotency:**
   - **Transaction-safe:** `0014` executed cleanly inside `BEGIN; ... ROLLBACK;` on PG17 with zero non-transactional statements (post-rollback `is_teacher_of_student_subject` count = `0`).
   - **Idempotency: FAIL (F-02)** — 2nd sequential pass fails at `0014:168` (`ai_messages_student_read` already exists).

---

## 3. SQL and Privilege Review

### 3.1 Functions & Triggers (PG17 Verified)

All 11 functions (`current_app_role`, `is_admin`, 7 helpers in `0014`, `guard_topic_doubts_student_update`, `guard_notifications_recipient_update`) verified in `pg_proc`:
- **Owner:** `postgres`
- **`SECURITY DEFINER`:** `true` on all 11
- **`search_path`:** `search_path=public` pinned on all 11
- **`anon` `EXECUTE`:** `true` on all 11 (**F-10**, INFO)
- **Trigger alphabetical execution order (PG17 verified):**
  - `topic_doubts`: `trg_guard_topic_doubts_student_update` → `trg_topic_doubts_updated_at`
  - `notifications`: `trg_guard_notifications_recipient_update` → `trg_notifications_updated_at`
  - Verified live in PG17: updating `is_read = TRUE` as Student A succeeded and advanced `updated_at` (`is_read|updated_at_advanced: true|true`); updating `title`, `recipient_user_id`, or `updated_at` directly raised `ERROR: Recipients may only update notification read status.`

### 3.2 Bare Column Shadowing Scan (`0001`–`0014`)

Automated AST/regex scan + PG17 `pg_policies.qual` inspection checked every `EXISTS` subquery:
- **`learning_materials_read_scoped` (`0014:353`, inherited from `0004:125`) — BUG CONFIRMED (F-01):**
  ```sql
  -- PG17 resolved pg_policies.qual:
  ... OR ((c.is_published = true) AND (c.is_published = true) AND (c.is_active = true) ...)
  ```
  `is_published = TRUE` binds to `chapters.is_published`, **never** `learning_materials.is_published`. **Fix:** qualify as `learning_materials.is_published = TRUE`.
- **Other `EXISTS` policies checked:** `teaching_progress_read_scoped`, `taq_read_scoped`, `ai_messages_student_read`, `doubts_student_insert_own`, `doubt_messages_*`, `concepts_read_scoped` (`0004`), `concepts_teacher_update_assigned` (`0004`), and `learning_materials_teacher_write_assigned` (`0004`) reference bare column names (`chapter_id`, `concept_id`, `attempt_id`, `doubt_id`, `session_id`, `student_id`, `subject_id`) that do **not** exist on the inner table, so PostgreSQL resolves them unambiguously to the outer table (verified `pg_policies.qual` on `teaching_progress_read_scoped` resolves to `concept_teaching_progress.concept_id`). Still, explicit table qualification is recommended in future edits.

### 3.3 Grants, Revokes & `ALTER DEFAULT PRIVILEGES` Comparison (PG17 Verified)

| Scenario | Pre-`0014` `pg_default_acl` (`public`) | Post-`0014` `pg_default_acl` (`public`) | Future Table (`0015+`) Grants (`anon` / `authenticated`) |
|---|---|---|---|
| **Pure-repo baseline** (`0001`–`0013` only, no pre-0001 Supabase ACL) | `authenticated=arwd/postgres, service_role=arwdDxtm/postgres` | `service_role=arwdDxtm/postgres` | **`(NONE)`** |
| **Supabase-like baseline** (pre-0001 `anon=arwdDxt, authenticated=arwdDxt, service_role=arwdDxtm`) | `anon=arwdDxt/postgres, authenticated=arwdDxt/postgres, service_role=arwdDxtm/postgres` | `anon=arwdDxt/postgres, authenticated=Dxt/postgres, service_role=arwdDxtm/postgres` | **`anon`: ALL 7 (`arwdDxt`)**; **`authenticated`: `TRUNCATE, TRIGGER, REFERENCES` (`Dxt`)** (**F-03**) |

Existing-table write privileges post-`0014` under Supabase-like baseline:
- **Properly locked down:** `student_chapter_mastery`, `test_attempt_questions`, `student_question_exposure`, `ai_doubt_messages`, `student_answers`, `concept_performance`, `revision_schedule`, `weekly_reports` (zero write privileges for `anon`/`authenticated`; `SELECT` only for `authenticated`); `notifications` (`SELECT, UPDATE` for `authenticated`; zero writes for `anon`); `topic_doubt_messages` (`SELECT, INSERT` for `authenticated`; `UPDATE`/`DELETE` revoked).
- **Remaining excess table privileges (RLS still protects rows):** `anon` retains `INSERT, UPDATE, DELETE` on 25 tables plus `INSERT` on `topic_doubt_messages` (because `0014:478` only revoked `UPDATE, DELETE`); `authenticated` retains `INSERT, UPDATE, DELETE` on those 25 tables.
- **Role scoping note:** `0014:464` omits `FOR ROLE postgres` (applies only to whichever role runs the migration). Hosted Supabase may also carry separate `pg_default_acl` rows owned by `supabase_admin` — inspect live `pg_default_acl` before staging apply.
- **Backend role safety:** `service_role` (`BYPASSRLS`) and `postgres` table owner retain full privileges throughout.

---

## 4. Four-Role RLS Regression Matrix (Local PG17 Execution)

Executed **111** real PostgreSQL 17 assertions across `Admin`, `Teacher` (Math, Science, Co-teacher Math 2, Inactive), `Student` (A: Math+Sci, B: Math only, Inactive), `Parent` (A→Stu A, B→Stu B, Inactive), `anon`, and `service_role`: **105/111 matched strict expectations; 6 exposed real gaps** (all captured in Sections 1 & 4–5).

| Area | Case | Role / Actor | Op | Expected | PG17 Actual | Status |
|---|---|---|---|---|---|---|
| **User activity** | Inactive student reads `topic_doubts`, `chapters`, `student_chapter_mastery` | Inactive Student | `SELECT` | `0` rows | `0` rows | PASS |
| User activity | Inactive teacher reads `topic_doubts`, `learning_materials` | Inactive Teacher | `SELECT` | `0` rows | `0` rows | PASS |
| User activity | Inactive parent reads `topic_doubts`, `test_attempts` | Inactive Parent | `SELECT` | `0` rows | `0` rows | PASS |
| User activity | Inactive student reads **own `notifications`** | Inactive Student | `SELECT` | `0` rows | **`1` row** | **GAP (F-05)** |
| User activity | `anon` reads `topic_doubts`, `notifications` | `anon` | `SELECT` | `0` rows | `0` rows | PASS |
| **Student ownership** | Student A reads own `test_attempts`, `test_attempt_questions` | Student A | `SELECT` | `1` row | `1` row | PASS |
| Student ownership | Student A reads Student B `test_attempts`, `taq`, `student_answers`, `ai_doubt_messages`, `topic_doubts` | Student A | `SELECT` | `0` rows | `0` rows | PASS |
| Student ownership | Student A updates `student_chapter_mastery` / deletes `student_answers` | Student A | `UPDATE`/`DELETE` | DENY | `permission denied` | PASS |
| **Teacher assignment** | Math teacher reads Stu A Math doubt & message | Teacher Math | `SELECT` | `1` row | `1` row | PASS |
| Teacher assignment | Math teacher reads Stu A **Science** doubt & message | Teacher Math | `SELECT` | `0` rows | `0` rows | PASS |
| Teacher assignment | Sci teacher reads Stu B `taq` (unassigned student) | Teacher Sci | `SELECT` | `0` rows | `0` rows | PASS |
| Teacher assignment | Math teacher reads Stu B `taq` (assigned student) | Teacher Math | `SELECT` | `1` row | `1` row | PASS |
| Teacher assignment | Math teacher reads Class 9 History chapter | Teacher Math | `SELECT` | `0` rows | `0` rows | PASS |
| **Parent linkage** | Parent A reads Stu A `test_attempts`, `taq`, `topic_doubts` | Parent A | `SELECT` | `1` row | `1` row | PASS |
| Parent linkage | Parent A reads Stu B `test_attempts`, `taq`, `topic_doubts` | Parent A | `SELECT` | `0` rows | `0` rows | PASS |
| Parent linkage | Parent A reads `ai_doubt_messages`, `topic_doubt_messages` | Parent A | `SELECT` | `0` rows | `0` rows | PASS |
| **Assessment attempts** | Student A inserts valid `in_progress` zero-score attempt | Student A | `INSERT` | ALLOW | ALLOW | PASS |
| Assessment attempts | Student A forges `status='evaluated'`, `chapter_passed=true`, `revision_score=5`, or `submitted_at` | Student A | `INSERT` | DENY | RLS error | PASS |
| Assessment attempts | Student A updates own attempt status | Student A | `UPDATE` | `0` rows | `0` rows | PASS |
| Assessment attempts | Student B inserts zero-score attempt on unassigned Sci chapter | Student B | `INSERT` | DENY | **ALLOW** | **GAP (F-08)** |
| Assessment attempts | Admin inserts `evaluated` attempt | Admin | `INSERT` | ALLOW | ALLOW | PASS |
| **AI messages** | Student A reads own AI message | Student A | `SELECT` | `1` row | `1` row | PASS |
| AI messages | Student A inserts forged `assistant` / `student` message | Student A | `INSERT` | DENY | `permission denied` | PASS |
| AI messages | Student A updates / deletes own AI message | Student A | `UPDATE`/`DELETE` | DENY | `permission denied` | PASS |
| AI messages | Admin reads all AI messages | Admin | `SELECT` | `2` rows | `2` rows | PASS |
| AI messages | `service_role` inserts assistant message | `service_role` | `INSERT` | ALLOW | ALLOW | PASS |
| **Doubts** | Student A inserts valid open doubt on active published concept | Student A | `INSERT` | ALLOW | ALLOW | PASS |
| Doubts | Student A forges `answered`, stolen `ai_session_id`, or archived concept | Student A | `INSERT` | DENY | RLS error | PASS |
| Doubts | Student A spoofs `origin_type='ai_escalation'`, `assigned_teacher_id`, `escalated_at` | Student A | `INSERT` | DENY | **ALLOW** | **GAP (F-07)** |
| Doubts | Student A updates `student_read_at` on own doubt | Student A | `UPDATE` | ALLOW | ALLOW | PASS |
| Doubts | Student A tampers with `teacher_answer`, `status`, or `created_at` | Student A | `UPDATE` | DENY | Trigger error | PASS |
| Doubts | Math teacher answers Stu A Math doubt | Teacher Math | `UPDATE` | ALLOW | ALLOW | PASS |
| Doubts | Math teacher answers Stu A **Science** doubt | Teacher Math | `UPDATE` | `0` rows | `0` rows | PASS |
| Doubts | Student A inserts message into open own doubt | Student A | `INSERT` | ALLOW | ALLOW | PASS |
| Doubts | Student A spoofs `sender_role='teacher'`, or posts to `resolved` doubt | Student A | `INSERT` | DENY | RLS error | PASS |
| Doubts | Math teacher posts to `expired` doubt or Science doubt | Teacher Math | `INSERT` | DENY | RLS error | PASS |
| Doubts | Teacher updates / Admin JWT deletes `topic_doubt_messages` | Teacher / Admin | `UPDATE`/`DELETE` | DENY | `permission denied` | PASS (F-09) |
| **Notifications** | Student A reads own / blocked from Student B | Student A | `SELECT` | `1` / `0` | `1` / `0` | PASS |
| Notifications | Student A sets `is_read=TRUE` (verifies `updated_at` advances) | Student A | `UPDATE` | ALLOW | ALLOW (`true\|true`) | PASS |
| Notifications | Student A tampers with `title`, `recipient_user_id`, or `updated_at` | Student A | `UPDATE` | DENY | Trigger error | PASS |
| Notifications | Student A / Admin JWT inserts or Student A deletes notification | Student / Admin | `INSERT`/`DELETE` | DENY | `permission denied` | PASS (F-09) |
| Notifications | `service_role` inserts notification / Admin JWT updates content | `service_role` / Admin | `INSERT`/`UPDATE` | ALLOW | ALLOW | PASS |
| **Teaching progress** | Math teacher reads own Math progress / blocked from Class 9 | Teacher Math | `SELECT` | `1` / `0` | `1` / `0` | PASS |
| Teaching progress | Sci teacher blocked from Math progress | Teacher Sci | `SELECT` | `0` rows | `0` rows | PASS |
| Teaching progress | Student A reads active published Math / blocked from inactive chapter | Student A | `SELECT` | `1` / `0` | `1` / `0` | PASS |
| Teaching progress | Student B blocked from Class 9 / Parent A reads Math / Admin reads all `3` | Mixed | `SELECT` | `0` / `1` / `3` | `0` / `1` / `3` | PASS |
| **Learning materials DB** | Student A reads published active Math mat / blocked from Sci & inactive ch | Student A | `SELECT` | `1` / `0` / `0` | `1` / `0` / `0` | PASS |
| Learning materials DB | **Student A reads unpublished Math mat** | Student A | `SELECT` | `0` rows | **`1` row** | **GAP (F-01)** |
| Learning materials DB | **Parent A reads unpublished Math mat** | Parent A | `SELECT` | `0` rows | **`1` row** | **GAP (F-01)** |
| Learning materials DB | Co-teacher Math 2 updates Math 1's DB row | Teacher Math 2 | `UPDATE` | `0` rows | `0` rows | PASS |

---

## 5. Storage Security Test Matrix (Local PG17 `storage.objects` Fixtures)

No live Storage objects were created, read, or modified. All checks ran against local PG17 `storage.objects` with `0003`/`0005`/`0014` policies:

| Test Case | Role / Actor | Op | Expected | PG17 Actual | Status |
|---|---|---|---|---|---|
| Authorized Student A downloads published active Math material | Student A | `SELECT` | `1` row | `1` row | PASS |
| Unauthorized Student B downloads Science material | Student B | `SELECT` | `0` rows | `0` rows | PASS |
| Unpublished material blocked for Student A & Parent A | Student A / Parent A | `SELECT` | `0` rows | `0` rows | PASS |
| Inactive chapter material blocked for Student A | Student A | `SELECT` | `0` rows | `0` rows | PASS |
| Parent A reads published active Math material | Parent A | `SELECT` | `1` row | `1` row | PASS |
| Assigned Math teacher uploads under own active chapter ID | Teacher Math | `INSERT` | ALLOW | ALLOW | PASS |
| Math teacher uploads under unassigned Science chapter | Teacher Math | `INSERT` | DENY | RLS error | PASS |
| Math teacher uploads under inactive Math chapter | Teacher Math | `INSERT` | DENY | RLS error | PASS |
| Math teacher updates own chapter file metadata | Teacher Math | `UPDATE` | ALLOW | ALLOW | PASS |
| Math teacher renames file to Science or inactive chapter (`WITH CHECK`) | Teacher Math | `UPDATE` | DENY | RLS error | PASS |
| **Co-teacher Math 2 overwrites Math 1's object in SAME chapter** | Teacher Math 2 | `UPDATE` | `0` rows | **`1` row** | **GAP (F-04)** |
| Inactive teacher blocked from Storage `SELECT` & `INSERT` | Inactive Teacher | `SELECT`/`INSERT` | `0` / DENY | `0` / RLS error | PASS |
| Admin uploads under inactive chapter & reads all `4` objects | Admin | `INSERT`/`SELECT` | ALLOW / `4` | ALLOW / `4` | PASS |
| `anon` blocked from Storage `SELECT` & `INSERT` | `anon` | `SELECT`/`INSERT` | `0` / DENY | `0` / RLS error | PASS |

**Signed URL Expiration Behavior (`apps/backend/app/services/storage_service.py:15–46`):**
- Backend calls `POST /storage/v1/object/sign/learning-materials/{clean_path}` with `service_role` and `expiresIn: 3600` (1 hour default).
- Signed URLs bypass RLS once issued and remain valid until expiration; deactivating a student or unpublishing a material does **not** revoke an already-issued URL (documented as **F-11**).

---

## 6. Backend Compatibility Results

Static inspection + full `pytest` suite (isolated SQLite fixtures, zero Gemini calls, zero live DB writes) verified:

| FastAPI Flow | Impact of Migration `0014` | Verification |
|---|---|---|
| Assessment creation & submission | Compatible (`postgres` `auth.uid() IS NULL` / `BYPASSRLS` bypasses student insert restriction) | `test_day4_assessments.py`, `test_phase15_chapter_mastery_gate.py`, `test_phase23b_runtime_stability.py` PASS |
| Subjective answer grading | Compatible (`student_answers` write revoke affects `anon`/`authenticated` only) | `test_day4_assessments.py`, `test_phase17_security_regression.py`, `test_phase26_functional_gaps.py` PASS |
| Teacher grading queue | Compatible | `test_phase26_functional_gaps.py` PASS |
| AI doubt message persistence | Compatible (`ai_doubt_messages` write revoke affects `anon`/`authenticated` only) | `test_ai_doubt_session.py` PASS |
| Doubt escalation & teacher replies | Compatible (uses required `concept_id`; `auth.uid() IS NULL` passes trigger guards) | `test_day9_doubts_and_reminders.py`, `test_phase14_doubt_threads_monitoring.py` PASS |
| Notification creation & read-status updates | Compatible (`NotificationDispatcher` inserts via backend role; `mark_notification_read` updates `is_read` only) | `test_day9_doubts_and_reminders.py`, `test_day10_expiry_and_admin_qgen.py` PASS |
| Learning-material upload & download | Compatible (`upload_material_bytes` uses `{chapter_id}/{uuid}{ext}` + `service_role`). **Note F-06:** add `chapter.is_active` and `storage_path` prefix validation in FastAPI for parity with `0014`. | `test_day3_learning.py` PASS |
| Parent multi-child isolation | Compatible | `test_phase26_functional_gaps.py` PASS |
| Student mastery & adaptive revision | Compatible (`student_chapter_mastery`, `student_question_exposure`, `test_attempt_questions` stay backend-writable) | `test_phase15_chapter_mastery_gate.py`, `test_phase16_adaptive_revision.py` PASS |
| Frontend boundary | Zero direct `supabase.from(...)`, `supabase.storage`, or `supabase.rpc(...)` calls in Admin or Mobile | `test_phase18a_migration_0014_static.py` PASS |

---

## 7. Migration Deployment Sequence (After Fixes Are Approved)

**Prerequisite:** Fix **F-01** and **F-02** (and optionally **F-03**, **F-04**, **F-05**) in `supabase/migrations/0014_security_and_rls_hardening.sql`, re-run the local PG17 harness to confirm **111/111** + 2nd-pass idempotency pass, and obtain explicit staging approval. Wrap execution inside a single transaction (`BEGIN; ... COMMIT;`) because PG17 verified zero non-transactional DDL.

| Step | Section | Preconditions | Expected Changes | Failure Points | Verification Query |
|---|---|---|---|---|---|
| **0** | Snapshot | Read-only maintenance window | Export current `pg_proc` defs, `pg_policies`, `pg_trigger`, `information_schema.role_table_grants`, `pg_default_acl` | Missing snapshot makes exact grant rollback impossible | Save snapshot JSON/SQL offline |
| **1** | §1 Helper functions (`0014:7–144`) | `public.users`, profiles, mappings, `subjects` exist | Replaces 6 helpers + adds `is_teacher_of_student_subject` | Signature mismatch or non-owner execution | Query `pg_proc` for `prosecdef=true`, `search_path=public`, `u.is_active = TRUE` |
| **2** | §2 `test_attempts` (`0014:146–164`) | Columns from `0001`+`0012` present | Replaces `test_attempts_student_insert` | Missing `0012` columns | Test student forged INSERT → fails; valid `in_progress` → passes |
| **3** | §3 `ai_doubt_messages` (`0014:166–175`) | **Fix F-02 first** (`DROP POLICY IF EXISTS ai_messages_student_read`) | Drops `FOR ALL`, adds `SELECT`-only policy | Re-run crashes if **F-02** unfixed | Re-run `0014` in staging transaction; verify `SELECT`-only |
| **4** | §4 `topic_doubts` & messages (`0014:177–303`) | `0007`+`0011` schema & trigger present | Subject-scoped teacher policies; active-agnostic trigger; closed/expired msg blocks | `NULL` `ai_session_id` or missing `concept_id` (verified `NOT NULL`) | Run student/teacher doubt matrix |
| **5** | §5 Scoped reads & `notifications` (`0014:305–403`) | **Fix F-01 first** (`learning_materials.is_published = TRUE`) | Drops `teaching_progress_read_auth`; updates `taq`, `learning_materials`, `notifications` + trigger | Unfixed **F-01** leaks unpublished material metadata | Inspect `pg_policies.qual` for `learning_materials.is_published = true` |
| **6** | §6 Storage & index (`0014:405–460`) | Execute as role owning `storage.objects` policies | Creates `idx_learning_materials_storage_path`; scopes `INSERT`/`UPDATE` + `WITH CHECK` | Permission error on `storage.objects` if not run as Supabase SQL owner | Verify `pg_policies` on `storage.objects` (`with_check=true` on `UPDATE`) |
| **7** | §7 Grants & defaults (`0014:462–488`) | **Review F-03** (`anon` + `Dxt` default ACLs + `FOR ROLE`) | Revokes `TRUNCATE, TRIGGER, REFERENCES`; tightens 10 tables; alters default privileges | Role mismatch (`postgres` vs `supabase_admin`) in `pg_default_acl` | Probe `pg_default_acl` + create/rollback dummy table |

---

## 8. Rollback and Recovery Plan

1. **In-Flight Failure (Atomic Transaction):** Because `0014` contains zero non-transactional DDL (`CREATE INDEX CONCURRENTLY`, `VACUUM`, `ALTER TYPE ... ADD VALUE`), executing inside `BEGIN; ... COMMIT;` rolls back **100% automatically** on any SQL error (proven in PG17).
2. **Post-Commit Rollback Feasibility — PARTIAL (Manual Snapshot Required):**
   - **Functions (§1, §4, §5):** Safely reversible by re-executing the prior `CREATE OR REPLACE FUNCTION` definitions from `0002`, `0004`, and `0011` and running `DROP FUNCTION IF EXISTS public.is_teacher_of_student_subject(UUID, UUID);`.
   - **Policies (§2–§6):** Safely reversible by dropping the new policy names and re-creating exact prior policies from `0002`, `0003`, `0004`, `0005`, `0007`, `0008`, `0011`, `0012`.
   - **Triggers (§5):** Safely reversible (`DROP TRIGGER IF EXISTS trg_guard_notifications_recipient_update ON public.notifications; DROP FUNCTION IF EXISTS public.guard_notifications_recipient_update();`).
   - **Index (§6):** Safely reversible (`DROP INDEX IF EXISTS public.idx_learning_materials_storage_path;`).
   - **Privileges & `ALTER DEFAULT PRIVILEGES` (§7) — LIMITATION:** PostgreSQL does **not** record prior ACLs. Exact restoration **requires the pre-deployment Step 0 snapshot** of `information_schema.role_table_grants` and `pg_default_acl`. Without that snapshot, rollback cannot reliably distinguish pre-existing Supabase default grants from `0006` grants.
   - **Data impact:** Zero rows are altered or deleted by `0014`, so no data restoration is required.

---

## 9. Automated Test Results

| Check | Command / Environment | Result |
|---|---|---|
| **Backend `pytest` (Phases 1–28)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **41 passed, 5 benign warnings, 0 failed** (`43.93s`) |
| **Static FastAPI RBAC AST scan** | `rbac_ast_scan.py` over `apps/backend/app/api/v1/*.py` | **117/117 guarded** (`118` total incl. public `GET /api/v1/health`; **`0` unguarded**) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` (`apps/admin`) | **Passed** (`1638 modules`, `508.81 kB`, `11.95s`) |
| **Mobile TypeScript check** | `npm run typecheck` (`apps/mobile`) | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **Static SQL validation** | `test_phase18a_migration_0014_static.py` + `audit_0014_static_deep.py` | **Static pytest passed**, but **deep audit caught F-01 & F-02** |
| **Local PG17 4-role RLS matrix** | Disposable PG17 (`127.0.0.1:55432`, `perc_test`) | **105/111 strict expectations passed; 6 gaps** (**F-01, F-04, F-05, F-07, F-08**) |
| **Local PG17 Storage matrix** | Disposable PG17 `storage.objects` (`perc_test`) | **16/17 strict expectations passed; 1 gap** (**F-04** co-teacher overwrite) |
| **Local PG17 idempotency (2nd pass)** | Re-running `0014` on `perc_test` | **FAILED** (**F-02**: `ai_messages_student_read` already exists) |
| **Local PG17 `BEGIN ... ROLLBACK`** | Dry-run on `perc_test` | **PASS** (100% transaction-safe) |

*(Note: Initial pytest invocation using root `.venv` failed with `ModuleNotFoundError: google`; re-running with `apps/backend/.venv` passed 41/41. Also confirmed disposable PG17 stopped with `pg_ctl status: no server running` and test databases dropped.)*

---

## 10. Remaining Risks and Limitations

- **No live Supabase execution of `0014`:** Hosted Supabase-specific behaviors (PostgREST JWT claims, `supabase_admin`-owned `pg_default_acl`, Storage HTTP API, and live RLS latency) can only be confirmed during an approved staging deployment.
- **Pre-existing unscoped `0002`/`0004` policies outside `0014`:** `tests`, `test_questions`, `questions`, `question_options`, `attendance`, `teacher_feedback`, `teacher_interventions`, `subjects_read_auth`, and `assignments_scoped_write` remain outside `0014` scope.
- **Backend `learning_materials` defense-in-depth (F-06):** `chapter.is_active` and `storage_path` prefix checks should be added to FastAPI teacher material routes separately.
- **Signed URL revocation (F-11):** 1-hour TTL signed URLs remain valid until expiry once generated.

---

## 11. Exact Actions Requiring Future Explicit Approval

1. **Patch `supabase/migrations/0014_security_and_rls_hardening.sql`:**
   - **Required (F-01):** Qualify `learning_materials.is_published = TRUE` at line `353`.
   - **Required (F-02):** Add `DROP POLICY IF EXISTS ai_messages_student_read ON public.ai_doubt_messages;` before line `168`.
   - **Recommended (F-03):** Extend `ALTER DEFAULT PRIVILEGES` to revoke `TRUNCATE, TRIGGER, REFERENCES` from `authenticated` and revoke defaults from `anon` (specifying `FOR ROLE postgres` and verifying `supabase_admin` ACLs); revoke `INSERT` from `anon` on `topic_doubt_messages`.
   - **Recommended (F-04):** Decide whether co-teachers in the same subject should be blocked from overwriting each other's `storage.objects` (`owner = auth.uid()` or `learning_materials.uploaded_by = auth.uid()`).
   - **Recommended (F-05):** Add `u.is_active = TRUE` check to `notifications_owner_select` and `notifications_owner_mark_read`.
   - **Optional (F-07, F-08):** Constrain doubt escalation metadata defaults on `doubts_student_insert_own` and enrollment check on `test_attempts_student_insert`.
2. **Update `test_phase18a_migration_0014_static.py`** to assert `learning_materials.is_published = TRUE` and matching `DROP POLICY IF EXISTS` for every `CREATE POLICY`.
3. **Re-run the local PG17 verification harness** against the patched `0014` and verify `111/111` + 2nd-pass idempotency pass.
4. **Capture live staging pre-deployment ACL/policy/function snapshot** (Step 0) before requesting approval to apply `0014` inside a single `BEGIN ... COMMIT;` transaction.
5. **Run live multi-role PostgREST + Storage smoke tests** immediately after approved staging deployment.
6. *(Separate backlog)* Fix **F-06** in `academic_service.py` (`chapter.is_active` and `storage_path` prefix validation).

---

## Final Decision

**NOT READY**

*Do not apply `supabase/migrations/0014_security_and_rls_hardening.sql` to staging or production until **F-01** (unpublished `learning_materials` column shadowing) and **F-02** (non-idempotent `ai_messages_student_read` creation) are resolved and re-verified.*

---

## Explicit Compliance Confirmation

- **Migration `0014` remains unapplied:** Confirmed (file untouched, never run on Supabase).
- **No live Supabase writes occurred:** Confirmed (zero connections made to live Supabase).
- **No live RLS or Storage policies were changed:** Confirmed.
- **No Gemini calls occurred:** Confirmed (all tests used mocks/local fixtures).
- **No secrets were exposed:** Confirmed (no `.env` values, tokens, passwords, API keys, or connection strings read or printed).
- **No Git operations or deployment occurred:** Confirmed.
- **Disposable local PG17 stopped:** Confirmed (`pg_ctl: no server running`).
