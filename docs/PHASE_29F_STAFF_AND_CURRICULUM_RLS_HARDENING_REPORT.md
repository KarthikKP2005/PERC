# PERC — Phase 29F: Staff & Curriculum RLS Hardening

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL CHANGES + DISPOSABLE LOCAL POSTGRESQL 17 ONLY  
**Hosted Supabase:** **NO CONNECTIONS MADE**  
**Migrations `0001`–`0014`:** Completely untouched (`0014` remains **unapplied**)  
**Migration `0015`:** [0015_staff_and_curriculum_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0015_staff_and_curriculum_rls_hardening.sql) (remains **unapplied**)  
**Final Decision:** **PASS WITH LIMITATIONS**

---

## 1. Executive Decision

**PASS WITH LIMITATIONS**

Migration `0015_staff_and_curriculum_rls_hardening.sql` resolves all seven Phase 29E (`0002`/`0004`) policy gaps locally with zero regressions:
- **All 82/82 security outcomes passed** on disposable PostgreSQL 17 (`81` matched exact harness expectations + `1` returned a strictly stronger `ERROR: permission denied for table subjects` for `anon` instead of `0` rows).
- **2-pass idempotency passed** (`rc=0`, `69 → 97` `public` policies, `0` duplicates, `0` tables missing RLS).
- **Transaction rollback passed** (`identical_policy_state = True`).
- **Precondition guard passed:** Attempting to apply `0015` without `0014` fails fast cleanly.
- **Full application regressions passed:** `43/43` backend `pytest`, Admin `tsc -b && vite build`, Mobile `typecheck`, and Expo Android export.

**Key Limitations (Why `PASS WITH LIMITATIONS`):**
1. **Explicit `0014` dependency:** `0015` requires `0014` to be applied first (uses `public.is_teacher_of_student_subject(UUID, UUID)` and `0014`'s `u.is_active = TRUE` / `s.is_active = TRUE` helper upgrades). Neither `0014` nor `0015` has been applied to hosted Supabase.
2. **No hosted Supabase execution or latency benchmark:** Local PG17 `EXPLAIN` plans confirm non-recursive hashed-SubPlan behavior, but cannot predict hosted Supabase query latency at production scale.

---

## 2. Initial Audit & Exact Baseline Policy Findings

Inspected `0001_initial_schema.sql`, `0002_rls_policies.sql`, `0004_rls_hardening.sql`, `0014_security_and_rls_hardening.sql`, `assessment_service.py`, `engagement_service.py`, `academic_service.py`, and `models/core.py`:

| ID | Table(s) | Prior Policy (`0002`/`0004`) | Baseline Defect |
|---|---|---|---|
| **F-01** | `tests` | `tests_read_auth`, `tests_staff_write` | Any teacher could edit/delete any other teacher's tests; any authenticated student/parent could read all published tests across unenrolled subjects |
| **F-02** | `test_questions` | `test_questions_staff` | Any teacher could read/write/delete test-question mappings across unassigned subjects and other teachers' tests |
| **F-03** | `questions`, `question_options` | `questions_staff_all`, `question_options_staff_all` | Any teacher could read/modify/delete questions & answer keys across unassigned subjects *(students/parents already blocked)* |
| **F-04** | `attendance` | `attendance_teacher_write` | Checked `is_teacher_of_student(student_id)` only — no `teacher_id` attribution or `subject_id` scope |
| **F-05** | `teacher_feedback`, `teacher_interventions` | `teacher_feedback_staff_write`, `interventions_staff` | No `teacher_id` attribution check for shared students |
| **F-06** | `assignments` | `assignments_scoped_write` | When `student_id IS NULL` (class-wide), omitted check for teacher assignment to `chapter_id`'s subject/class |
| **F-07** | `subjects` | `subjects_read_auth` | `auth.uid() IS NOT NULL` — allowed inactive users and exposed archived/unrelated subjects |

---

## 3. Schema Relationships & Authorization Assumptions

Verified directly from `0001_initial_schema.sql`, `models/core.py`, and service code:
- **Critical FK finding:** `tests.teacher_id`, `attendance.teacher_id`, `teacher_feedback.teacher_id`, `teacher_interventions.teacher_id`, and `assignments.teacher_id` ALL reference **`public.teacher_profiles(id)`**, **NOT** `public.users(id)` (`auth.uid()`). Checking `teacher_id = auth.uid()` would always fail.
- **Backend compatibility verified:**
  - `assessment_service.py`: `list_tests_teacher`, `get_test_detail_teacher`, `update_test_status_teacher`, `list_test_attempts_teacher` all strictly enforce `Test.teacher_id == tp.id`.
  - `engagement_service.py`: `list_teacher_interventions` and `review_teacher_intervention` strictly enforce `TeacherIntervention.teacher_id == tp.id`; `record_attendance_batch` and `create_teacher_feedback` set `teacher_id = tp.id` (FastAPI connects as `postgres` with `BYPASSRLS`, so backend batch overwrites remain unobstructed while direct PostgREST cannot spoof another teacher).
  - `academic_service.py`: `list_subjects` defaults to `is_active = True`; admins pass `include_archived=True`.
- **New minimal helper (`public.is_current_teacher_profile(target_teacher_id UUID)`):**
  - `LANGUAGE SQL STABLE SECURITY DEFINER SET search_path = public`
  - Checks `teacher_profiles tp JOIN users u ON u.id = tp.user_id WHERE tp.id = target_teacher_id AND tp.user_id = auth.uid() AND u.is_active = TRUE`.
  - Least-privilege execute: `REVOKE EXECUTE ... FROM PUBLIC, anon; GRANT EXECUTE ... TO authenticated, service_role;` (verified `anon=false auth=true srv=true` in PG17).
  - Zero recursive RLS risk (reads only `teacher_profiles` + `users`).

---

## 4. Exact Migration Changes

Created:
- [0015_staff_and_curriculum_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0015_staff_and_curriculum_rls_hardening.sql) (unapplied)
- [test_phase29f_migration_0015_static.py](file:///c:/Client/PERC/apps/backend/tests/test_phase29f_migration_0015_static.py)

Zero changes to migrations `0001`–`0014` or backend application code. Explicit precondition guard raises an exception if `public.is_teacher_of_student_subject(uuid,uuid)` (`0014`) is missing.

---

## 5. Policy-by-Policy `USING` & `WITH CHECK` Summary

| Area | Policies Replaced / Created | `USING` (Existing Rows) | `WITH CHECK` (Proposed Rows) |
|---|---|---|---|
| **F-01 `tests`** | Drops `tests_read_auth`, `tests_staff_write`; creates `tests_read_scoped`, `tests_admin_all`, `tests_teacher_insert/update/delete` | Admin OR (`teacher` & owns `teacher_id` & assigned to `subject_id`); read also allows `published` for enrolled student/linked parent | Same ownership + `subject_id` assignment + active matching `chapter_id` (when non-null) |
| **F-02 `test_questions`** | Drops `test_questions_staff`; creates `test_questions_admin_all`, `test_questions_teacher_select/insert/update/delete` | Admin OR owns parent `tests` row & assigned to `t.subject_id` | Same + `question_id → concepts → chapters.subject_id = t.subject_id` |
| **F-03 `questions`** | Drops `questions_staff_all`; creates `questions_admin_all`, `questions_teacher_select/insert/update/delete` | Admin OR `concepts → chapters` assigned subject | Same + `ch.is_active = TRUE AND con.is_active = TRUE` |
| **F-03 `question_options`** | Drops `question_options_staff_all`; creates `question_options_admin_all`, `question_options_teacher_select/insert/update/delete` | Admin OR `questions → concepts → chapters` assigned subject | Same + `ch.is_active = TRUE AND con.is_active = TRUE` |
| **F-04 `attendance`** | Drops `attendance_teacher_write`; creates `attendance_admin_all`, `attendance_teacher_insert/update/delete` *(keeps `attendance_read_scoped`)* | Admin OR `is_current_teacher_profile(teacher_id)` & subject-scoped (or `is_teacher_of_student` when `subject_id IS NULL`) | Same + active `student_subject_mapping`/`subjects` when `subject_id IS NOT NULL`, or assigned active subject matching `student_profiles.class_id` when `subject_id IS NULL` |
| **F-05 `teacher_feedback`** | Drops `teacher_feedback_staff_write`; creates `teacher_feedback_admin_all`, `teacher_feedback_teacher_insert/update/delete` *(keeps `teacher_feedback_read_scoped`)* | Admin OR `is_current_teacher_profile(teacher_id)` & `is_teacher_of_student(student_id)` | Same + `concept_id` subject match (when non-null) + `test_attempt.student_id = student_id` (when non-null) |
| **F-05 `teacher_interventions`** | Drops `interventions_staff`; creates `interventions_admin_all`, `interventions_teacher_select/insert/update/delete` | Admin OR `is_current_teacher_profile(teacher_id)` & `is_teacher_of_student(student_id)` | Same ownership + student assignment |
| **F-06 `assignments`** | Drops `assignments_scoped_write`; creates `assignments_admin_all`, `assignments_teacher_insert/update/delete` *(keeps `assignments_read_strict`)* | Admin OR `is_current_teacher_profile(teacher_id)` & `chapter_id` assigned subject & (`student_id IS NULL` OR `is_teacher_of_student_subject`) | Same + `ch.is_active`, `s.is_active`, `s.class_id = assignments.class_id`, active `student_subject_mapping` (when student-specific), active matching `concept_id` (when non-null) |
| **F-07 `subjects`** | Drops `subjects_read_auth`; creates `subjects_read_scoped` | Admin (incl. archived) OR active assigned teacher OR active enrolled student / linked parent (active subjects only) | N/A (`SELECT` only) |

---

## 6. Test Identities & Role Matrix (Disposable PG17)

- `Admin A` (`admin`, active)
- `Teacher A` (`teacher`, active, assigned **Math-10** for Student A & Student B)
- `Teacher B` (`teacher`, active, assigned **Sci-10** for Student A; owns a test in Math-10 to test co-teacher ownership isolation)
- `Student A` (`student`, active, Class 10, enrolled Math-10 + Sci-10 + archived subject)
- `Student B` (`student`, active, Class 10, enrolled Math-10 only)
- `Student C` (`student`, active, Class 9, enrolled History-9 only)
- `Parent A` (`parent`, active, linked to Student A)
- `Inactive User` (`teacher`, `is_active = FALSE`, mapped to Math-10)
- `anon` (unauthenticated role)

---

## 7. Positive & Negative Test Results (PG17 — `82` Assertions)

- **Exact harness pass count:** `81/82` matched exact string expectation; **1** (`anon` reads `subjects`) returned **`ERROR: permission denied for table subjects`** (strictly stronger than `count=0`, so **82/82 security outcomes satisfied**).
- **F-01 `tests` (16/16 PASS):** Admin reads/edits all (4); Teacher A reads own (2), edits own (1 row), blocked from Teacher B Sci test (0 rows), blocked from Teacher B **same-subject Math** test (0 rows), blocked from delete (0 rows), blocked from reassigning `teacher_id` or `subject_id` (RLS error), blocked from inserting unassigned Sci or inactive chapter (RLS error), valid insert ALLOW; Student B sees only published Math (2); Parent A sees published Math+Sci (3); Student A cannot insert/update.
- **F-02 `test_questions` (10/10 PASS):** Admin reads all (2); Teacher A reads own (1), updates own (1 row), blocked from Teacher B's (0 rows) & delete (0 rows), blocked from moving `test_id` to Teacher B's test or inserting Sci question into Math test (RLS error), valid Math insert ALLOW; Student A & Parent A blocked (`0` rows).
- **F-03 `questions` & `question_options` (14/14 PASS):** Admin reads all (2); Teacher A reads/inserts only Math (1), blocked from Sci question/option/delete/inactive chapter; Student A & Parent A blocked (`0` rows) from `questions` and `question_options` (answer keys protected).
- **F-04 `attendance` (11/11 PASS):** Teacher A records Math & NULL-subject class-wide for Stu A (ALLOW), blocked from spoofing Teacher B, unassigned Sci, unassigned Class 9 Stu C, updating/deleting Teacher B's row (0 rows), or reassigning `teacher_id` (RLS error); Student A & Parent A read-only (3); Admin writes as Teacher B (ALLOW).
- **F-05 `teacher_feedback` & `teacher_interventions` (13/13 PASS):** Teacher A creates own feedback/intervention (ALLOW), blocked from Teacher B attribution, unassigned Sci `concept_id`, Student B's `test_attempt_id`, editing Teacher B's rows (0 rows), or reassigning `teacher_id` (RLS error); Parent A sees only `requires_parent_visibility = TRUE` feedback (1); Admin reads all interventions (2).
- **F-06 `assignments` (10/10 PASS):** Teacher A creates class-wide Math & student-specific Stu A assignments (ALLOW), blocked from class-wide unassigned Sci, wrong `class_id`, inactive chapter, unassigned Stu C, changing `chapter_id` to Sci, or deleting Teacher B's assignment (0 rows); Student A & Parent A read class-wide assignments (2).
- **F-07 `subjects` (7/7 security outcomes satisfied):** Inactive user `0` rows; `anon` `permission denied`; Admin `4` (incl. archived); Teacher A `1` (active Math only); Student A `2` (active Math+Sci, no archived/Hist); Student B `1` (active Math); Parent A `2`.
- **Regression (1/1 PASS):** Student A reads published Math chapter (`1`).

---

## 8. PostgreSQL 17 Migration / Idempotency / Rollback Results

- **Dependency guard (`0015` without `0014`):** `rc=3`, `ERROR: Migration 0015 requires migration 0014 (public.is_teacher_of_student_subject) to be applied first.`
- **Transaction rollback (`BEGIN; <0015> ROLLBACK;`):** **PASS** (`pre_count = 69`, `identical_policy_state = True`).
- **2-pass idempotency:** **PASS** (`rc=0`, `69 → 97` `public` policies, `0` duplicate policy names, `tables without RLS: (NONE)`).
- **Helper privileges:** `is_current_teacher_profile(uuid)` verified `anon=false auth=true srv=true`.

---

## 9. Performance Comparison (Local PG17 `EXPLAIN`)

| Query (Authenticated Role) | Pre-`0015` Plan | Post-`0015` Plan |
|---|---|---|
| `SELECT id FROM public.tests;` (Teacher A) | `Seq Scan` (`cost=0.00..175.60`) | `Seq Scan` with helper filters (`cost=0.00..574.80`, zero recursion) |
| `SELECT id FROM public.questions;` (Teacher A) | `Seq Scan` (`cost=0.00..88.75`) | `Seq Scan` with **`hashed SubPlan 4`** (`ANY (concept_id = ...)` — non-correlated!) |
| `SELECT id FROM public.question_options;` (Teacher A) | `Seq Scan` (`cost=0.00..157.00`) | `Seq Scan` with **`hashed SubPlan 12`** (`ANY (question_id = ...)` — non-correlated!) |
| `SELECT id FROM public.subjects;` (Student A) | `Seq Scan` (`cost=0.00..136.90`) | `Seq Scan` with helper filters (`cost=0.00..720.88`, zero recursion) |

*(Note: Local tiny-fixture planner costs do **not** represent hosted Supabase latency; PostgreSQL automatically converts the `EXISTS` checks on `questions` and `question_options` into hashed SubPlans, avoiding per-row correlated scans.)*

---

## 10. Full Application Regression Results

| Check | Command | Result |
|---|---|---|
| **Backend `pytest` (Phases 1–28 + 18A + 29C + 29F static)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`43 passed, 5 benign warnings, 0 failed`** (`44.40s`) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `15.57s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **PG17 Phase 29F matrix** | `pg17_phase29f_verify.py` | **81/82 exact + 1 strictly stronger `anon` deny; 0 unexpected access** |

---

## 11. Remaining Limitations & Unresolved Concerns

- **Deployment order dependency:** `0014` must be deployed and verified on staging **before** `0015` (and remember `0014` §6 requires `supabase_storage_admin` ownership).
- **Hosted Supabase verification deferred:** Neither `0014` nor `0015` has been executed against hosted Supabase; planner timings and live PostgREST behavior require post-apply smoke tests.
- **No change to table-level grants in `0015`:** `0015` relies on `0014`'s revokes for `anon`/`PUBLIC`/`MAINTAIN`/default ACLs.
- **Pre-existing `classes` / `academic_calendar` / `teacher_profiles` read policies (`0002`):** Outside the 7 Phase 29E items; still use `auth.uid() IS NOT NULL` and can be reviewed separately if direct PostgREST hardening continues.

---

## 12. Explicit Confirmation

- **Hosted Supabase connections:** **NONE**.
- **Migrations `0014` and `0015` applied to hosted Supabase:** **NO** (both remain unapplied locally).
- **Migrations `0001`–`0014` modified in Phase 29F:** **NO**.
- **Live policies, grants, tables, records, or migration tracking modified:** **NO**.
- **Gemini API calls:** **NONE**.
- **Secrets or credentials read/printed/exposed:** **NONE**.
- **Git operations, commits, pushes, or deployments:** **NONE**.
- **Disposable PG17 stopped & temporary DB (`perc_29f`) dropped:** **Confirmed**.

Stopped after creating this report as requested. Do not begin Phase 29G or any deployment work until explicitly approved.
