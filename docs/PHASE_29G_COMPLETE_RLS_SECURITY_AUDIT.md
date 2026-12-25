# PERC — Phase 29G: Complete RLS Security Audit & Authorization Regression

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL AUDIT + DISPOSABLE LOCAL POSTGRESQL 17 ONLY  
**Hosted Supabase:** **NO CONNECTIONS MADE**  
**Migrations `0001`–`0015`:** Completely untouched (`0014` and `0015` both remain **unapplied**)  
**Migration `0016`:** **Design only** (not created; see Section 10)  
**Final Decision:** **PASS WITH LIMITATIONS**

---

## 1. Executive Decision

**PASS WITH LIMITATIONS**

Across all **35 `public` tables**, **97 policies** (local `0001`–`0015`), and **13 custom functions**:
- **0 tables** missing RLS, **0 tables** with zero policies, **0 duplicate** policy names, **0 recursive** RLS plans, and **0 permissive OR overrides** defeating `0014`/`0015` protections.
- All **43/43 backend `pytest` tests**, Admin build, Mobile `typecheck`, and Expo Android export pass.
- Prior **Phase 29C** (`127/127` PG17), **Phase 29E** (`MAINTAIN` + Storage ownership rehearsal), and **Phase 29F** (`82/82` PG17 outcomes) suites remain intact with migrations `0014` and `0015` untouched.

**Remaining Gaps Justifying Optional Migration `0016` (Design in Section 10):**
- **3 `MEDIUM` direct-PostgREST read leaks** inherited from `0002` (`classes_read_auth`, `academic_calendar_read_auth`, `teacher_profiles_read` all use `auth.uid() IS NOT NULL`, exposing rows to inactive users and across classes/teachers).
- **1 `LOW/MEDIUM` `0004` write gap** on `concept_teaching_progress` (`teaching_progress_scoped_write` omits `u.is_active = TRUE` and subject assignment check).
- **4 `LOW` hygiene/defense-in-depth items** (`learning_materials_teacher_write_assigned` missing `c.is_active`, self-read/mapping policies omitting `u.is_active`, `PUBLIC`/`anon` `EXECUTE` on older helper functions, and `teacher_profiles` column minimization).
- *(None are FastAPI bypasses — all 117/117 non-health routes enforce RBAC in FastAPI and neither frontend makes direct PostgREST/Storage calls.)*

---

## 2. Complete Table-by-Table Policy Inventory (`35` Tables, `97` Policies, Local `0001`–`0015`)

All 35 tables have `rowsecurity = true`, **`restrictive_policies = (NONE)`**, **`duplicate_policies = (NONE)`**, and **`anon_privs = NONE`** (after `0014` revokes; PG17 `MAINTAIN` also revoked).

| Table | RLS | # | `authenticated` Privs | Policies (`cmd`) |
|---|---|---:|---|---|
| `academic_calendar` | `true` | 2 | `D,I,S,U` | `academic_calendar_admin_write(ALL)`; `academic_calendar_read_auth(SELECT)` |
| `ai_doubt_messages` | `true` | 2 | `S` | `ai_messages_admin_select(SELECT)`; `ai_messages_student_read(SELECT)` |
| `ai_doubt_sessions` | `true` | 2 | `D,I,S,U` | `ai_sessions_student_own(ALL)`; `ai_sessions_admin_select(SELECT)` |
| `assignments` | `true` | 5 | `D,I,S,U` | `assignments_admin_all(ALL)`; `assignments_teacher_delete(DELETE)`; `assignments_teacher_insert(INSERT)`; `assignments_read_strict(SELECT)`; `assignments_teacher_update(UPDATE)` |
| `attendance` | `true` | 5 | `D,I,S,U` | `attendance_admin_all(ALL)`; `attendance_teacher_delete(DELETE)`; `attendance_teacher_insert(INSERT)`; `attendance_read_scoped(SELECT)`; `attendance_teacher_update(UPDATE)` |
| `chapters` | `true` | 2 | `D,I,S,U` | `chapters_staff_write(ALL)`; `chapters_read_scoped(SELECT)` |
| `classes` | `true` | 2 | `D,I,S,U` | `classes_admin_write(ALL)`; `classes_read_auth(SELECT)` |
| `concept_performance` | `true` | 1 | `S` | `concept_perf_read_scoped(SELECT)` |
| `concept_teaching_progress` | `true` | 2 | `D,I,S,U` | `teaching_progress_scoped_write(ALL)`; `teaching_progress_read_scoped(SELECT)` |
| `concepts` | `true` | 3 | `D,I,S,U` | `concepts_admin_write(ALL)`; `concepts_read_scoped(SELECT)`; `concepts_teacher_update_assigned(UPDATE)` |
| `learning_materials` | `true` | 3 | `D,I,S,U` | `learning_materials_admin_write(ALL)`; `learning_materials_teacher_write_assigned(ALL)`; `learning_materials_read_scoped(SELECT)` |
| `notifications` | `true` | 2 | `S,U` | `notifications_owner_select(SELECT)`; `notifications_owner_mark_read(UPDATE)` |
| `parent_profiles` | `true` | 2 | `D,I,S,U` | `parent_profiles_admin_write(ALL)`; `parent_profiles_read(SELECT)` |
| `question_options` | `true` | 5 | `D,I,S,U` | `question_options_admin_all(ALL)`; `question_options_teacher_delete(DELETE)`; `question_options_teacher_insert(INSERT)`; `question_options_teacher_select(SELECT)`; `question_options_teacher_update(UPDATE)` |
| `questions` | `true` | 5 | `D,I,S,U` | `questions_admin_all(ALL)`; `questions_teacher_delete(DELETE)`; `questions_teacher_insert(INSERT)`; `questions_teacher_select(SELECT)`; `questions_teacher_update(UPDATE)` |
| `revision_schedule` | `true` | 1 | `S` | `revision_schedule_read_scoped(SELECT)` |
| `student_answers` | `true` | 1 | `S` | `student_answers_read_scoped(SELECT)` |
| `student_chapter_mastery` | `true` | 1 | `S` | `scm_read_scoped(SELECT)` |
| `student_parent_mapping` | `true` | 2 | `D,I,S,U` | `mappings_admin_all(ALL)`; `spm_parent_read(SELECT)` |
| `student_profiles` | `true` | 2 | `D,I,S,U` | `student_profiles_admin_write(ALL)`; `student_profiles_read_authorized(SELECT)` |
| `student_question_exposure` | `true` | 1 | `S` | `sqe_read_scoped(SELECT)` |
| `student_subject_mapping` | `true` | 2 | `D,I,S,U` | `ssm_admin_write(ALL)`; `ssm_read_scoped(SELECT)` |
| `subjects` | `true` | 2 | `D,I,S,U` | `subjects_admin_write(ALL)`; `subjects_read_scoped(SELECT)` |
| `teacher_feedback` | `true` | 5 | `D,I,S,U` | `teacher_feedback_admin_all(ALL)`; `teacher_feedback_teacher_delete(DELETE)`; `teacher_feedback_teacher_insert(INSERT)`; `teacher_feedback_read_scoped(SELECT)`; `teacher_feedback_teacher_update(UPDATE)` |
| `teacher_interventions` | `true` | 5 | `D,I,S,U` | `interventions_admin_all(ALL)`; `interventions_teacher_delete(DELETE)`; `interventions_teacher_insert(INSERT)`; `interventions_teacher_select(SELECT)`; `interventions_teacher_update(UPDATE)` |
| `teacher_profiles` | `true` | 2 | `D,I,S,U` | `teacher_profiles_admin_write(ALL)`; `teacher_profiles_read(SELECT)` |
| `teacher_student_mapping` | `true` | 2 | `D,I,S,U` | `tsm_admin_write(ALL)`; `tsm_read_scoped(SELECT)` |
| `test_attempt_questions` | `true` | 1 | `S` | `taq_read_scoped(SELECT)` |
| `test_attempts` | `true` | 2 | `D,I,S,U` | `test_attempts_student_insert(INSERT)`; `test_attempts_read_scoped(SELECT)` |
| `test_questions` | `true` | 5 | `D,I,S,U` | `test_questions_admin_all(ALL)`; `test_questions_teacher_delete(DELETE)`; `test_questions_teacher_insert(INSERT)`; `test_questions_teacher_select(SELECT)`; `test_questions_teacher_update(UPDATE)` |
| `tests` | `true` | 5 | `D,I,S,U` | `tests_admin_all(ALL)`; `tests_teacher_delete(DELETE)`; `tests_teacher_insert(INSERT)`; `tests_read_scoped(SELECT)`; `tests_teacher_update(UPDATE)` |
| `topic_doubt_messages` | `true` | 5 | `I,S` | `doubt_messages_student_insert(INSERT)`; `doubt_messages_teacher_insert(INSERT)`; `doubt_messages_admin_read(SELECT)`; `doubt_messages_student_read(SELECT)`; `doubt_messages_teacher_read(SELECT)` |
| `topic_doubts` | `true` | 7 | `D,I,S,U` | `doubts_admin_all(ALL)`; `doubts_student_insert_own(INSERT)`; `doubts_parent_read_linked(SELECT)`; `doubts_student_read_own(SELECT)`; `doubts_teacher_read_assigned(SELECT)`; `doubts_student_mark_read(UPDATE)`; `doubts_teacher_answer_assigned(UPDATE)` |
| `users` | `true` | 2 | `D,I,S,U` | `users_admin_all(ALL)`; `users_select_self_or_admin(SELECT)` |
| `weekly_reports` | `true` | 1 | `S` | `weekly_reports_read_scoped(SELECT)` |

*(Totals: `35` tables, `97` policies, `0` tables without RLS, `0` tables with zero policies.)*

---

## 3. Audit of `classes`, `academic_calendar`, and `teacher_profiles`

Backed by code inspection (`academic_service.py`, `dashboard_service.py`, `engagement_service.py`) and live PG17 probes:

### A. `classes` (`classes_read_auth`, `classes_admin_write`)
- **Legitimate usage:** Students read own `class_id`; parents read linked children's `class_id`; teachers read classes of assigned subjects; Admins manage all (incl. archived).
- **Actual PG17 result:** Admin=`3`, Teacher A=`3`, Student A=`3`, Parent A=`3`, **Inactive Teacher=`3`**, **Inactive Student=`3`** (expected: Teacher A/Student A/Parent A=`1`, Inactive=`0`). Archived Class 8 leaked to every authenticated user.
- **Writes:** Properly blocked (`Teacher A INSERT` → RLS error); `anon SELECT` → `permission denied`.

### B. `academic_calendar` (`academic_calendar_read_auth`, `academic_calendar_admin_write`)
- **Legitimate usage:** `engagement_service.py:484–491` & `dashboard_service.py:48–60` filter by student/child `class_id`; `dashboard_service.py:213–222` filters by teacher `assigned_subject_ids`; Admins manage all.
- **Actual PG17 result:** Admin=`4`, Teacher A=`4`, Student A=`4`, Student B=`4`, Parent A=`4`, **Inactive Teacher=`4`**, **Inactive Student=`4`** (cross-class + archived event leaked to all authenticated users).
- **Writes:** Properly blocked (`Teacher A INSERT` → RLS error).

### C. `teacher_profiles` (`teacher_profiles_read`, `teacher_profiles_admin_write`)
- **Legitimate usage:** Teachers read own profile; students/parents only need teacher identity (`full_name` via FastAPI) for mapped teachers; Admins manage all.
- **Actual PG17 result:** Admin=`3`, Teacher A=`3`, Student A=`3`, Student B=`3`, Parent A=`3`, **Inactive Teacher=`3`**, **Inactive Student=`3`** (`employee_code`, `qualification`, `subject_expertise` exposed across all roles and inactive accounts).
- **Writes:** Properly blocked (`Teacher A UPDATE own` → `0` rows).

---

## 4. Permissive Policy OR-Combination Findings

Checked every table with `>1` policy on the same command **and** all `24` tables combining `FOR ALL` with command-specific policies:
- **Zero unintended overrides** on any `0014` or `0015` hardened table (`assignments`, `attendance`, `question_options`, `questions`, `subjects`, `teacher_feedback`, `teacher_interventions`, `test_questions`, `tests`, `topic_doubts`, `topic_doubt_messages`, `ai_doubt_messages`, `notifications`, `test_attempts`, `test_attempt_questions`). On all of those, the `FOR ALL` policy is strictly `public.is_admin()`.
- **2 minor `0004` `FOR ALL` findings noted:**
  1. `learning_materials`: `learning_materials_teacher_write_assigned (ALL)` omits `c.is_active = TRUE` (teacher who uploaded a material in a now-archived chapter can still read/edit/delete the DB row, though `0014` blocks Storage uploads/updates on inactive chapters).
  2. `concept_teaching_progress`: `teaching_progress_scoped_write (ALL)` checks only `tp.user_id = auth.uid()` without `u.is_active = TRUE` or subject assignment validation.

---

## 5. Helper-Function & `EXECUTE` Privilege Audit (`13` Custom Functions)

*(Extensions functions from `pgcrypto` are standard `SECURITY INVOKER` helpers and out of custom RLS scope.)*

| Function Signature | Owner | Mode | `search_path` | `PUBLIC` | `anon` | `auth` | `service_role` | Active Check? | Recursion Risk |
|---|---|---|---|---|---|---|---|---|---|
| `current_app_role()` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`is_active=TRUE`) | None |
| `is_admin()` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`is_active=TRUE`) | None |
| `is_student_owner(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_teacher_of_student(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_parent_of_student(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_teacher_assigned_to_subject(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_student_enrolled_in_subject(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_parent_linked_to_subject(uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_teacher_of_student_subject(uuid, uuid)` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014`) | None |
| `is_current_teacher_profile(uuid)` | `postgres` | `DEFINER` | `public` | **`false`** | **`false`** | `true` | `true` | Yes (`0015`) | None |
| `guard_topic_doubts_student_update()` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014` trigger) | None |
| `guard_notifications_recipient_update()` | `postgres` | `DEFINER` | `public` | `true` | `true` | `true` | `true` | Yes (`0014` trigger) | None |
| `set_updated_at()` | `postgres` | `INVOKER` | **`NONE`** | `true` | `true` | `true` | `true` | N/A (trigger) | None |

No overloads exist on any custom function. None leak row data to `anon` (all return `false`/`NULL` when `auth.uid()` is NULL), and trigger functions cannot be invoked directly. Revoking `PUBLIC, anon` `EXECUTE` from the 10 pre-`0015` helpers/triggers is recommended in `0016` purely for consistency.

---

## 6. Four-Role & Inactive-User Test Matrix (Local PG17)

| Probe | Role | Actual PG17 Result | Assessment |
|---|---|---|---|
| `classes SELECT` (3 total: C10, C9, C8 archived) | Admin / Teacher A / Stu A / Par A / Inact T / Inact S | `3 / 3 / 3 / 3 / 3 / 3` | **GAP G-01 (MEDIUM)** |
| `classes SELECT` | `anon` | `ERROR: permission denied for table classes` | PASS (table priv) |
| `classes INSERT` | Teacher A | `ERROR: new row violates row-level security policy` | PASS |
| `academic_calendar SELECT` (4 total) | Admin / Teacher A / Stu A / Stu B / Par A / Inact T / Inact S | `4 / 4 / 4 / 4 / 4 / 4 / 4` | **GAP G-02 (MEDIUM)** |
| `academic_calendar INSERT` | Teacher A | `ERROR: new row violates row-level security policy` | PASS |
| `teacher_profiles SELECT` (3 total) | Admin / Teacher A / Stu A / Stu B / Par A / Inact T / Inact S | `3 / 3 / 3 / 3 / 3 / 3 / 3` | **GAP G-03 (MEDIUM)** |
| `teacher_profiles UPDATE` (own) | Teacher A | `0` rows affected | PASS |
| `users SELECT` (self) | Inactive Teacher | `1` row | **GAP G-06 (LOW)** — self-read |
| `student_profiles SELECT` (self) | Inactive Student | `1` row | **GAP G-06 (LOW)** — self-read |
| `parent_profiles SELECT` (self) | Parent A | `1` row | PASS |
| `teacher_student_mapping SELECT` | Inactive Teacher / Stu A | `0` / `2` | PASS *(note: `tp.user_id` lacks `is_active`)* |
| `student_parent_mapping SELECT` | Parent A | `1` | PASS *(note: `pp.user_id` lacks `is_active`)* |
| `student_subject_mapping SELECT` | Inactive Student | `0` | PASS (`0014` helper) |
| `service_role SELECT users` / `classes` | `service_role` | `8` / `3` | PASS (`BYPASSRLS`) |

---

## 7. Direct Database / PostgREST-Equivalent Results

- Verified `SET LOCAL ROLE authenticated` + `request.jwt.claim.sub` and `SET LOCAL ROLE anon` directly in PG17.
- Clearly separated **table-privilege denials** (`anon` on `classes` → `permission denied`) from **RLS denials** (`Teacher A INSERT` on `classes`/`academic_calendar` → RLS violation; `UPDATE` on `teacher_profiles` → `0` rows).
- All Phase 29C (`127/127`), Phase 29E (`MAINTAIN` + Storage ownership), and Phase 29F (`82/82` security outcomes) guarantees remain intact.

---

## 8. Performance Observations (Local PG17 `EXPLAIN`)

- `classes`, `academic_calendar`, `teacher_profiles`: `Seq Scan` with `auth.uid() IS NOT NULL` (trivial, zero recursion).
- `topic_doubts`: `Seq Scan` with helper predicates (zero recursion).
- `learning_materials`: **`hashed SubPlan 2`** + `EXISTS(SubPlan 3)` (zero recursion).
- `assignments`: **`hashed SubPlan 2`** + **`hashed SubPlan 4`** (zero recursion).
- `attendance`: `Seq Scan` with helper predicates (zero recursion).
- **No recursive policy evaluation** detected anywhere. *(Local tiny-fixture planner costs do not predict hosted Supabase production latency.)*

---

## 9. Confirmed Findings & Severity Register

| Severity | ID | Affected Object | Exploit / Exposure Scenario | Recommended Fix | New Migration? |
|---|---|---|---|---|---|
| **MEDIUM** | **G-01** | `classes` (`classes_read_auth`) | Inactive users and cross-class students/parents/teachers list all active & archived classes via direct PostgREST | Replace with `classes_read_scoped` | Yes (`0016`) |
| **MEDIUM** | **G-02** | `academic_calendar` (`academic_calendar_read_auth`) | Inactive users and cross-class users read all calendar events via direct PostgREST | Replace with `academic_calendar_read_scoped` | Yes (`0016`) |
| **MEDIUM** | **G-03** | `teacher_profiles` (`teacher_profiles_read`) | Any authenticated user (incl. inactive & unrelated students/parents) reads all teachers' `employee_code`, `qualification`, `subject_expertise` | Replace with `teacher_profiles_read_scoped` | Yes (`0016`) |
| **LOW/MED** | **G-04** | `concept_teaching_progress` (`teaching_progress_scoped_write`) | Inactive teacher or unassigned teacher can write progress rows via direct PostgREST | Require `is_current_teacher_profile(teacher_id)` + `is_teacher_assigned_to_subject` | Yes (`0016`) |
| **LOW** | **G-05** | `learning_materials` (`learning_materials_teacher_write_assigned`) | Co-owner teacher can modify DB row on inactive chapter (Storage blocked by `0014`) | Add `c.is_active = TRUE` on `INSERT`/`UPDATE` | Yes (`0016`) |
| **LOW** | **G-06** | `users`, `student_profiles`, `parent_profiles`, `tsm`, `spm` self/mapping reads | Deactivated users can still read their own profile/mapping rows (`id = auth.uid()` without `is_active = TRUE`) | Decide if deactivated self-read is desired for UX; otherwise add `current_app_role() IS NOT NULL` | Optional (`0016`) |
| **LOW** | **G-07** | Pre-`0015` helper functions (`10`) | `EXECUTE` granted to `PUBLIC, anon` (non-exploitable when `auth.uid()` is NULL) | `REVOKE EXECUTE ... FROM PUBLIC, anon` | Yes (`0016`) |
| **INFO** | **G-08** | `set_updated_at()` | `SECURITY INVOKER` with `search_path = NONE` | Optional `SET search_path = public` | Optional (`0016`) |
| **INFO** | **G-09** | `teacher_profiles` column scope | Even mapped students/parents reading via PostgREST see `employee_code`/`qualification` | Use a safe public view if direct PostgREST is ever exposed | Future |

---

## 10. Proposed Migration `0016_remaining_rls_hardening.sql` Design (Not Created)

*(Depends on `0014` and `0015` being applied first; design only — no file created in Phase 29G.)*

1. **Precondition guard:** Confirm `public.is_current_teacher_profile(uuid)` (`0015`) exists.
2. **`classes_read_scoped` (`SELECT`):** `is_admin()` OR (`is_active = TRUE` AND (`teacher` assigned to any active subject in `classes.id`, OR `student_profiles.class_id = classes.id` with active user, OR linked parent's child has `class_id = classes.id` with active user)).
3. **`academic_calendar_read_scoped` (`SELECT`):** `is_admin()` OR active class-member student/parent (checking `classes.is_active = TRUE`) OR active teacher assigned to `subject_id` (or any active subject in `class_id` when `subject_id IS NULL`).
4. **`teacher_profiles_read_scoped` (`SELECT`):** `is_admin()` OR (`current_app_role() IS NOT NULL` AND (`user_id = auth.uid()` OR mapped via active `teacher_student_mapping` to student or parent's linked child)).
5. **`teaching_progress_scoped_write` split:** Replace with `teaching_progress_admin_all` + teacher `INSERT`/`UPDATE`/`DELETE` requiring `is_current_teacher_profile(teacher_id)` and `concepts → chapters` assigned active subject.
6. **`learning_materials_teacher_write_assigned`:** Split or tighten with `c.is_active = TRUE` on writes.
7. **Function `EXECUTE` hygiene:** `REVOKE EXECUTE ... FROM PUBLIC, anon` on the 10 pre-`0015` helper/trigger functions; optionally pin `SET search_path = public` on `set_updated_at()`.
8. **Optional decision needed before creating `0016`:** Confirm whether deactivated users should keep self-read on `users`/`student_profiles`/`parent_profiles` (**G-06**) to display an "account deactivated" notice.

---

## 11. Full Application Regression Results

| Check | Command / Environment | Result |
|---|---|---|
| **PG17 Phase 29G complete audit (35 tables, 97 policies, 13 functions)** | `pg17_phase29g_complete_audit.py` | **EXIT `0`** (all findings documented; `perc_29g` dropped) |
| **Backend `pytest` (Phases 1–28 + 18A + 29C + 29F static)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`43 passed, 5 benign warnings, 0 failed`** (`44.89s`) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `15.89s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **Prior PG17 Phase 29C/E/F suites** | Unchanged migrations `0014` & `0015` | `127/127` (29C/E) & `82/82` outcomes (29F) remain current |

---

## 12. Remaining Deployment Risks

- **Migration chain order:** Must deploy in strict sequence `0014` (Part A `public` + Part B `storage.objects` via authorized owner) → `0015` → *(optional)* `0016`.
- **Hosted `supabase_storage_admin` ownership & `supabase_admin` default ACLs** (from Phases 29D/29E) remain deployment prerequisites.
- **Unrecorded `0005`–`0013` in `supabase_migrations.schema_migrations`** (from Phase 29D) remains documented.
- **Pre-deployment snapshot & live multi-role PostgREST/Storage smoke tests** are required immediately after any future approved staging deployment.

---

## 13. Explicit Safety Compliance Confirmation

- **Hosted Supabase connections:** **NONE**.
- **Migrations `0014` and `0015` applied or modified:** **NO** (both remain unapplied and unchanged).
- **Migrations `0001`–`0015` modified:** **NO**.
- **Migration `0016` created:** **NO** (design documented only).
- **Live policies, grants, tables, records, or migration tracking modified:** **NO**.
- **Gemini API calls:** **NONE**.
- **Secrets or credentials inspected/printed/exposed:** **NONE**.
- **Git operations, commits, pushes, or deployments:** **NONE**.
- **Disposable PG17 stopped & temporary DB (`perc_29g`) dropped:** **Confirmed**.

Stopped as instructed. Do not start Phase 29H or deployment until this report is reviewed and explicitly approved.
