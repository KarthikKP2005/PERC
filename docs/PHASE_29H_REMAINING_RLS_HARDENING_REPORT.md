# PERC — Phase 29H: Remaining RLS Hardening & Authorization Regression

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL IMPLEMENTATION + DISPOSABLE POSTGRESQL 17 ONLY  
**Hosted Supabase:** **NO CONNECTIONS MADE**  
**Migrations `0001`–`0015`:** Completely untouched  
**Migrations `0014`, `0015`, `0016`:** **ALL UNAPPLIED** on hosted Supabase  
**Final Decision:** **PASS WITH LIMITATIONS**

---

## 1. Executive Decision

**PASS WITH LIMITATIONS**

Migration [0016_remaining_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0016_remaining_rls_hardening.sql) remediates all eight Phase 29G findings (`G-01` through `G-08`) locally, with **G-09** (`teacher_profiles` column minimization) documented below:
- **PG17 Phase 29H matrix:** **`62/62` PASSED, `0` FAILED** (including `0014`/`0015` non-regression assertions).
- **Dependency guard (`0016` without `0015`):** **PASS** (fails fast cleanly).
- **Transaction rollback (`BEGIN; ... ROLLBACK;`):** **PASS** (identical policy names, function `EXECUTE` privileges, and `search_path` configs).
- **2-pass idempotency:** **PASS** (`rc=0`, `97 → 102` `public` policies, `0` duplicates, `0` tables missing RLS).
- **All 14 custom functions:** **`pub=false`, `anon=false`, `auth=true`, `srv=true`**, **`search_path=public`**.
- **Full app regressions:** **`44/44` backend `pytest`**, Admin `tsc -b && vite build`, Mobile `typecheck`, and Expo Android export all passed.

**Limitations (Why `PASS WITH LIMITATIONS`):**
1. Local PG17 verification does not certify hosted Supabase behavior — migrations `0014` → `0015` → `0016` remain unapplied and require explicit staging approval (remember `0014` §6 `storage.objects` ownership by `supabase_storage_admin`).
2. `academic_calendar_read_scoped` expands inner RLS checks (`SubPlan 11/24/46/68` in local PG17 `EXPLAIN`) — non-recursive, but monitor query cost if direct PostgREST calendar queries are ever exposed at scale.
3. **G-09 (`teacher_profiles` column exposure):** Mapped students/parents still see non-public columns (`employee_code`, `qualification`, `subject_expertise`) if querying `teacher_profiles` directly via PostgREST (recommended mitigation documented in Section 3).

---

## 2. Initial Findings & Exact Fixes

| ID | Prior Gap (Phase 29G) | Resolution in `0016` |
|---|---|---|
| **G-01** | `classes_read_auth` exposed all active & archived classes to inactive/cross-class users | Replaced with `classes_read_scoped` (`is_active = TRUE` for non-admins; scoped to active teacher's subject class, student's class, or parent's linked child's class) |
| **G-02** | `academic_calendar_read_auth` exposed all events across classes and to inactive users | Replaced with `academic_calendar_read_scoped` (requires active class; teachers scoped to assigned `subject_id` or class of active assigned subject when `subject_id IS NULL`; students/parents scoped to active own/linked class) |
| **G-03** | `teacher_profiles_read` exposed all teacher profiles to inactive & unrelated users | Replaced with `teacher_profiles_read_scoped` using new `SECURITY DEFINER` helper `public.is_teacher_mapped_to_current_viewer(UUID)` to avoid RLS recursion with `teacher_student_mapping` |
| **G-04** | `teaching_progress_scoped_write` checked only `tp.user_id = auth.uid()` | Replaced with `teaching_progress_admin_all` + attributed `INSERT`/`UPDATE`/`DELETE` policies requiring `is_current_teacher_profile(teacher_id)` and active assigned `concepts → chapters → subjects` matching `class_id` |
| **G-05** | `learning_materials_teacher_write_assigned` omitted `c.is_active = TRUE` | Replaced with `learning_materials_teacher_insert/update/delete` requiring `uploaded_by = auth.uid()`, `c.is_active = TRUE`, `s.is_active = TRUE`, and `is_teacher_assigned_to_subject(c.subject_id)` *(preserves Admin & `0014` Storage checks)* |
| **G-06** | Self-read & mapping policies (`users`, `student_profiles`, `parent_profiles`, `tsm`, `spm`) allowed inactive users | Added `public.current_app_role() IS NOT NULL` / `= 'parent'` / `public.is_current_teacher_profile(teacher_id)` (also breaks `tsm ↔ teacher_profiles` recursion) |
| **G-07** | Pre-`0015` helpers/triggers granted `EXECUTE` to `PUBLIC, anon` | Revoked `EXECUTE` from `PUBLIC, anon` and explicitly granted to `authenticated, service_role` across all 12 pre-`0015` functions + new helper |
| **G-08** | `public.set_updated_at()` lacked pinned `search_path` | Recreated with `SET search_path = public` (trigger verified firing cleanly) |
| **G-09** | `teacher_profiles` non-public columns (`employee_code`, `qualification`, `subject_expertise`) | Analyzed & documented below (no breaking grant change made blindly) |

---

## 3. G-09 Column Exposure Analysis (`teacher_profiles`)

- Neither Admin Web nor Mobile queries `teacher_profiles` directly via PostgREST — all lookups go through FastAPI (`postgres` `BYPASSRLS`), which returns only `full_name` to students/parents.
- **If direct PostgREST access is ever exposed to students/parents:** create a safe view `public.teacher_directory_v` (`SELECT tp.id AS teacher_id, u.full_name FROM public.teacher_profiles tp JOIN public.users u ON u.id = tp.user_id WHERE u.is_active = TRUE AND (public.is_admin() OR tp.user_id = auth.uid() OR public.is_teacher_mapped_to_current_viewer(tp.id))` using `security_invoker = false` owned by `postgres`, with `REVOKE ALL FROM PUBLIC, anon; GRANT SELECT TO authenticated, service_role;`) and restrict `public.teacher_profiles` `SELECT` to Admin + owning teacher only (or column-grant `(id, user_id)`).
- Left unapplied in `0016` so no existing direct SQL expectation on `teacher_profiles` breaks unexpectedly.

---

## 4. Final Migration Contents & Dependencies

- **Created:**
  - [0016_remaining_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0016_remaining_rls_hardening.sql) (unapplied)
  - [test_phase29h_migration_0016_static.py](file:///c:/Client/PERC/apps/backend/tests/test_phase29h_migration_0016_static.py)
- **Strict migration chain:** `0001`–`0013` → `0014` → `0015` → `0016`.
- **Precondition guards in `0016`:** Fails fast if either `public.is_teacher_of_student_subject(uuid,uuid)` (`0014`) or `public.is_current_teacher_profile(uuid)` (`0015`) is missing.
- **New helper:** `public.is_teacher_mapped_to_current_viewer(UUID)` (`STABLE`, `SECURITY DEFINER`, `SET search_path = public`, `pub=false, anon=false, auth=true, srv=true`).

---

## 5. Policy-by-Policy `USING` & `WITH CHECK` Summary

| Table | Replaced / New Policies | `USING` | `WITH CHECK` |
|---|---|---|---|
| `classes` | `classes_read_scoped` (`SELECT`) | `is_admin()` OR (`is_active = TRUE` AND assigned teacher / active student / active linked parent) | N/A |
| `academic_calendar` | `academic_calendar_read_scoped` (`SELECT`) | `is_admin()` OR active class + (teacher assigned to `subject_id` or class if NULL; student/linked parent in class) | N/A |
| `teacher_profiles` | `teacher_profiles_read_scoped` (`SELECT`) | `is_admin()` OR (`teacher` & `user_id = auth.uid()`) OR (`student`/`parent` & `is_teacher_mapped_to_current_viewer(id)`) | N/A |
| `concept_teaching_progress` | `teaching_progress_admin_all`, `teaching_progress_teacher_insert/update/delete` | Admin OR (`teacher` & `is_current_teacher_profile(teacher_id)` & assigned `concepts → chapters.subject_id`) | Same + `con.is_active`, `ch.is_active`, `s.is_active`, `s.class_id = class_id` |
| `learning_materials` | `learning_materials_teacher_insert/update/delete` *(keeps `learning_materials_admin_write` & `read_scoped`)* | `teacher` & `uploaded_by = auth.uid()` & active chapter + active assigned subject | Identical |
| `users` | `users_select_self_or_admin` (`SELECT`) | `is_admin()` OR (`id = auth.uid()` AND `current_app_role() IS NOT NULL`) | N/A |
| `student_profiles` | `student_profiles_read_authorized` (`SELECT`) | `is_admin()` OR (`user_id = auth.uid()` AND `current_app_role() IS NOT NULL`) OR `is_teacher_of_student(id)` OR `is_parent_of_student(id)` | N/A |
| `parent_profiles` | `parent_profiles_read` (`SELECT`) | `is_admin()` OR (`user_id = auth.uid()` AND `current_app_role() IS NOT NULL`) | N/A |
| `teacher_student_mapping` | `tsm_read_scoped` (`SELECT`) | `is_admin()` OR `is_current_teacher_profile(teacher_id)` OR `is_student_owner(student_id)` | N/A |
| `student_parent_mapping` | `spm_parent_read` (`SELECT`) | `is_admin()` OR (`parent` & matching `parent_profiles.user_id = auth.uid()`) OR `is_student_owner(student_id)` | N/A |

---

## 6. Function Privilege Audit (All `14` Custom Functions Post-`0016`)

Verified in PG17:
- `current_app_role()`, `is_admin()`, `is_student_owner(uuid)`, `is_teacher_of_student(uuid)`, `is_parent_of_student(uuid)`, `is_teacher_assigned_to_subject(uuid)`, `is_student_enrolled_in_subject(uuid)`, `is_parent_linked_to_subject(uuid)`, `is_teacher_of_student_subject(uuid,uuid)`, `is_current_teacher_profile(uuid)`, `is_teacher_mapped_to_current_viewer(uuid)`, `guard_topic_doubts_student_update()`, `guard_notifications_recipient_update()` → **`secdef=true`, `search_path=public`, `pub=false`, `anon=false`, `auth=true`, `srv=true`**.
- `set_updated_at()` → **`secdef=false`, `search_path=public`, `pub=false`, `anon=false`, `auth=true`, `srv=true`**.

---

## 7. PostgreSQL 17 Test Matrix (`62/62` Passed, `0` Failed)

| Area | Assertions | Result |
|---|---:|---|
| **G-01 `classes`** (Admin=3, T-A=1, Stu-A=1, Stu-B=1, Par-A=1, Inact-T=0, Inact-S=0, `anon`=DENY, T-A INSERT=DENY) | 9/9 | **PASS** |
| **G-02 `academic_calendar`** (Admin=5, T-A=2, T-B=2, Stu-A=3, Stu-B=1, Par-A=3, Inact-T=0, Inact-S=0, T-A INSERT=DENY) | 9/9 | **PASS** |
| **G-03 `teacher_profiles`** (Admin=3, T-A=1, T-B=1, Stu-A=2, Stu-B=0, Par-A=2, Inact-T=0, Inact-S=0, T-A UPDATE=0 rows) | 9/9 | **PASS** |
| **G-04 `concept_teaching_progress`** (own active UPDATE ALLOW; spoof T-B, Sci concept, inactive ch, wrong class, edit T-B, inactive teacher all DENY; Admin ALLOW) | 8/8 | **PASS** |
| **G-05 `learning_materials`** (active own UPDATE ALLOW; inactive ch UPDATE/DELETE=`0` rows, INSERT=DENY; Sci INSERT=DENY; Admin inactive UPDATE ALLOW) | 6/6 | **PASS** |
| **G-06 Inactive self-read & mappings** (Inactive T/S/P blocked from `users`, profiles, `tsm`, `spm`; active reads & Admin=9 preserved) | 11/11 | **PASS** |
| **G-07 Function `EXECUTE`** (`anon` denied `is_admin()`, `current_app_role()`, `is_teacher_mapped_to_current_viewer()`) | 3/3 | **PASS** |
| **G-08 `set_updated_at()`** (trigger advances `updated_at` on `authenticated` `is_read` update: `true\|true`) | 1/1 | **PASS** |
| **Non-regression (`0014`/`0015`/`service_role`)** (unpublished material `0`, `ai_doubt_messages` INSERT DENY, cross-teacher `tests` `0` rows, `questions` student `0`, `anon MAINTAIN = 0/35`, `service_role` users=9) | 6/6 | **PASS** |

**`EXPLAIN` Non-Recursion Check:** `classes` (hashed SubPlans 2/4/10), `academic_calendar` (SubPlan 11 + hashed SubPlans 24/46/68), `teacher_profiles` (`is_teacher_mapped_to_current_viewer`), `teacher_student_mapping` (`is_current_teacher_profile`). **Zero recursive RLS.**

---

## 8. Idempotency & Rollback Evidence

- **Missing-`0015` guard:** `rc=3`, `ERROR: Migration 0016 requires migration 0015 (public.is_current_teacher_profile) to be applied first.`
- **Rollback (`BEGIN; <0016> ROLLBACK;`):** **PASS** (`pre_pol_count=97`, `identical_policies_and_privs=True`).
- **2-pass idempotency:** **PASS** (`rc=0`, `97 → 102` `public` policies, `tables without RLS: (NONE)`, `duplicate policy names: (NONE)`).

---

## 9. Full Application Regression Results

| Check | Command | Result |
|---|---|---|
| **Backend `pytest` (Phases 1–28 + 18A + 29C + 29F + 29H static)** | `apps/backend/.venv/Scripts/pytest.exe -v` | **`44 passed, 5 benign warnings, 0 failed`** (`41.25s`) |
| **Admin TypeScript & prod build** | `npx tsc -b && npm run build` | **Passed** (`1638 modules`, `508.81 kB`, `9.09s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export** | `EXPO_NO_TELEMETRY=1 npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, temp dir removed) |
| **PG17 Phase 29H suite** | `pg17_phase29h_verify.py` | **`62/62` passed, `0` failed** |

---

## 10. Remaining Limitations & Deployment Prerequisites

- **Strict deployment order:** `0014` (Part A `public` + Part B `storage.objects` via `supabase_storage_admin`-authorized channel) → `0015` → `0016`.
- **Hosted Supabase verification pending:** Pre-deployment snapshot, `supabase_admin` default ACL awareness, unrecorded `0005`–`0013` in `schema_migrations`, and post-apply live multi-role PostgREST/Storage smoke tests remain required.
- **G-09 (`teacher_profiles` column scope):** Consider safe view / column grants if direct PostgREST access is ever exposed.
- **`academic_calendar` `EXPLAIN` note:** Monitor latency if direct PostgREST calendar queries grow large; non-recursive today.

---

## Final Decision

**PASS WITH LIMITATIONS**

*Local migrations `0014`, `0015`, and `0016` form a consistent, idempotent, transaction-safe RLS hardening chain verified on disposable PostgreSQL 17 and full app regressions (`44/44` pytest, Admin build, Mobile typecheck, Expo Android export). Ready for explicit staging deployment planning and approval — local testing does not replace live hosted Supabase verification.*

---

## Explicit Safety Compliance Confirmation

- **Hosted Supabase connections:** **NONE**.
- **Migrations `0014`, `0015`, and `0016` applied to hosted Supabase:** **NO** (all three remain unapplied locally).
- **Migrations `0001`–`0015` modified:** **NO**.
- **Live policies, grants, tables, records, or migration tracking modified:** **NO**.
- **Gemini API calls:** **NONE**.
- **Secrets or credentials read/printed/exposed:** **NONE**.
- **Git operations, commits, pushes, or deployments:** **NONE**.
- **Disposable PG17 stopped & temporary DB (`perc_29h`) dropped:** **Confirmed**.

Stopped after producing this report as requested. Do not begin deployment work until explicitly approved.
