# PERC – Day 7: Live Supabase Integration Verification Report

**Project:** PERC (Personalized Student Learning & Performance Management Platform)  
**Target Supabase Project:** `ldxswkcqmxomyifqnwyl` (`https://ldxswkcqmxomyifqnwyl.supabase.co`)  
**Verification Date:** 2026-12-16  
**Status:** **PASSED (Phases 1–6 verified after final fixes; live test data cleaned)**

---

## 1. Executive Summary

All 7 phases of the Day 7 live verification plan were executed sequentially against the live Supabase instance (PostgreSQL via pooler, Supabase Auth JWKS `ES256`, PostgREST with live RLS policies, and Supabase Storage private bucket `learning-materials`) alongside the full local regression suite.

Live integration testing uncovered **3 critical security/infrastructure gaps** and **4 runtime/ORM integration issues** that local SQLite unit tests could not detect. Each issue was fixed without weakening RLS or hardcoding credentials, and all live and regression checks were re-run and passed after the final edits.

---

## 2. Phase-by-Phase Execution & Results

### Phase 1 – Live Database, RLS & Schema Verification (`PASSED`)
Verified directly against PostgreSQL using `DATABASE_URL` via `phase1_db_verify.py`:
- **Public Tables:** `28 / 28` expected tables verified (`missing: []`, `extra: []`).
- **Row Level Security:** Enabled (`rowsecurity = true`) on all `28 / 28` public tables (`rls_disabled: []`).
- **Public RLS Policies:** `49` active policies verified; `0` tables without policies.
- **Helper Functions:** All required security helper functions present (`missing: []`).
- **Auth Foreign Key:** `fk_users_auth_users` verified on `public.users`: `FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE`.
- **Private Storage Bucket:** Bucket `learning-materials` verified with `public = false`, plus `3` scoped Storage policies (`INSERT`, `UPDATE`, `SELECT`).
- **Migrations Applied:** `0001_initial_schema.sql` through `0006_postgres_role_grants.sql`.
- **Post-Cleanup Database State:** `public.users = 0`, `auth.users = 0` (`@perc-verify.test` records and test classes/objects cleaned).

---

### Phase 2 – Authentication & JWKS Verification (`PASSED`)
Verified against live Supabase Auth (`/auth/v1/token` and `/auth/v1/.well-known/jwks.json`) and FastAPI `decode_supabase_jwt`:
- Real user sign-in via Supabase publishable key verified for all 4 roles:
  - `admin`: `alg=ES256`, `aud=authenticated`, `iss_match=True`, `role=admin`
  - `teacher`: `alg=ES256`, `aud=authenticated`, `iss_match=True`, `role=teacher`
  - `student`: `alg=ES256`, `aud=authenticated`, `iss_match=True`, `role=student`
  - `parent`: `alg=ES256`, `aud=authenticated`, `iss_match=True`, `role=parent`
- **Negative JWT Security Tests:**
  - Forged `HS256` token signed with the JWKS `kid` rejected with HTTP `401`.
  - Tampered `ES256` signature rejected with HTTP `401`.

---

### Phase 3 – Live PostgreSQL RLS Security Verification (`PASSED`)
Verified via PostgREST (`/rest/v1/*`) using **authenticated per-role user JWTs + publishable key** (no service-role bypass):
- **Admin:** Reads all test `student_profiles` (`count: 2`).
- **Teacher:** Strictly scoped to assigned student only (`True`).
- **Student:** Reads only own `student_profiles` row and enrolled published Mathematics chapter (`True`).
- **Parent:** Reads linked child only; unlinked parent receives `0` rows (`True`).
- **Write Isolation:** Student direct `POST` to `concept_performance` denied by RLS (`403`).

---

### Phase 4 – Private Storage & Signed URL Verification (`PASSED`)
Verified directly against Supabase Storage (`learning-materials` private bucket) using per-role authenticated JWTs:
- **Uploads:** Admin and assigned Teacher uploads succeeded.
- **Authorized Reads:** Admin, assigned Teacher, enrolled Student, and linked Parent all received `200 OK`.
- **Unauthorized Reads:** Unenrolled Student, unlinked Parent, unassigned Teacher, and anonymous (`anon`) requests were all **DENIED**.
- **Signed URLs:** Pre-signed URL returned `200` before expiration and was rejected (`400`) after expiration.

---

### Phase 5 – Live FastAPI End-to-End Integration (`PASSED`)
Executed against live `uvicorn` (`app.main:app` on `127.0.0.1:8018`) backed by live Supabase PostgreSQL, Supabase Auth, and Supabase Storage:
1. **`/api/v1/health` & `/api/v1/auth/me`:** Verified `200 OK` and correct role mapping for `admin`, `teacher`, `student`, and `parent`.
2. **Role Overviews & RBAC:** `/admin/overview` (`200` admin, `403` student), `/teacher/overview` (`200`), `/student/overview` (`200`), `/parent/overview` (`200`).
3. **Academic Seeding & 1:1 Auth Provisioning:**
   - `POST /api/v1/admin/syllabus/initialize-cbse-10/{class_id}` -> `200 OK` (`concepts_created == 8`).
   - `POST /api/v1/admin/syllabus/initialize-cbse-10-questions/{class_id}` -> `200 OK` (`questions_created == 18`).
   - `POST /api/v1/admin/students` -> `201 Created` (verified 1:1 `auth.users` provisioning via Supabase Auth Admin API).
   - `POST /api/v1/admin/teachers` -> `201 Created` (verified `TEXT[]` `subject_expertise` + `auth.users` provisioning).
4. **Learning Content & Isolation:** Student sees enrolled Mathematics subject (`1` subject, `4` concepts), fetches live signed Storage URL (`200`), receives `403` for unenrolled Science chapter and `404` for unpublished draft chapter.
5. **Practice Arena, Weekly Tests & Subjective Grading:** Submitted 5 practice misses (`201 Created`, triggering `RevisionSchedule` `UUID[]` insert and `TeacherIntervention` creation), started & submitted Weekly Test (`pending_review`), evaluated subjective answer as teacher (`evaluated`), and verified student progress & weak-concept analytics (`200 OK`).
6. **Teacher Attendance & Intervention Review:** Recorded attendance (`201 Created`) and approved teacher intervention via auditable `/teacher/interventions/{id}/review` (`200 OK`, `status == "approved"`).
7. **Parent Access & Weekly Reports:** Admin generated weekly reports (`200 OK`); linked parent accessed child `/progress`, `/attendance`, and `/reports` (`200 OK`); unlinked parent denied with `403 Forbidden` across all three endpoints.

---

### Phase 6 – Regression Testing (`PASSED` after final code edits)
Executed after all Day 7 backend, model, and test fixes:
- **Backend `pytest` Suite (`apps/backend`):** `14 passed, 1 warning in 9.73s` (`exit 0`) across `test_day1_foundation.py` through `test_day6_integration.py` (with isolated `_env_file=None` test settings).
- **Admin Web Production Build (`apps/admin`):** `tsc -b && vite build` passed (`1637 modules transformed`, built in `12.80s`, `exit 0`).
- **Mobile TypeScript Check (`apps/mobile`):** `tsc --noEmit` passed (`exit 0`).
- **Android Expo Bundle Export (`apps/mobile`):** `npx expo export --platform android` passed (`2721 modules`, `81116ms`, Android `.hbc` bundle `5.7 MB`, `17 Assets`, `exit 0`).

---

## 3. Issues Discovered & Fixes Applied

| Severity | Area | Issue Discovered | Root Cause | Fix Applied |
|---|---|---|---|---|
| **Critical (Security)** | JWT / Auth Verification | JWKS `ES256` verification failed (`MissingCryptographyError`), while `.env` held the JWKS `kid` in `SUPABASE_JWT_SECRET` and `HS256` was not blocked when `supabase_url` was set. | Missing `cryptography` extra on `PyJWT`; `decode_supabase_jwt` allowed `HS256` without enforcing `iss` or disabling symmetric decoding when JWKS was active. | Updated [requirements.txt](file:///c:/Client/PERC/apps/backend/requirements.txt) to `PyJWT[crypto]>=2.9.0`; updated [config.py](file:///c:/Client/PERC/apps/backend/app/core/config.py) & [security.py](file:///c:/Client/PERC/apps/backend/app/core/security.py) to add `supabase_allow_hs256` (default `False`), disable `HS256` when `supabase_url` is configured, and enforce `issuer`; cleared `SUPABASE_JWT_SECRET` in `apps/backend/.env`. |
| **Critical (Security)** | Storage & User FK | Broad Storage `SELECT` policy allowed any authenticated user to read `learning-materials`; `public.users.id` lacked FK enforcement to `auth.users(id)`. | Initial Storage SELECT rule checked only `bucket_id`; migration 0001 did not link `auth.users`. | Applied [0005_storage_and_user_fk_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0005_storage_and_user_fk_hardening.sql) adding `fk_users_auth_users` and replacing Storage `SELECT` with subject-scoped policy. |
| **High (Infrastructure)** | PostgREST / RLS Grants | Authenticated PostgREST RLS queries failed with `42501: permission denied for table student_profiles`. | Direct SQL migrations did not explicitly `GRANT` schema/table/sequence/function privileges to Postgres `authenticated` and `service_role`. | Applied [0006_postgres_role_grants.sql](file:///c:/Client/PERC/supabase/migrations/0006_postgres_role_grants.sql) preserving RLS across all 28 tables. |
| **High (Integration)** | User Provisioning | `POST /api/v1/admin/students` and `/teachers` failed against live DB with `fk_users_auth_users` violation because only a random local UUID was generated. | Backend did not call Supabase Auth Admin API when creating students/teachers/parents. | Added [auth_provisioning.py](file:///c:/Client/PERC/apps/backend/app/services/auth_provisioning.py) (`provision_supabase_auth_user`) and wired it in [academic_service.py](file:///c:/Client/PERC/apps/backend/app/services/academic_service.py) & [admin_academic.py](file:///c:/Client/PERC/apps/backend/app/api/v1/admin_academic.py). |
| **High (ORM / Schema)** | PostgreSQL Array Types | `POST /api/v1/student/practice/submit` threw HTTP `500` (`DatatypeMismatch: column "recommended_question_ids" is of type uuid[] but expression is of type jsonb`). Schema inspection showed the same mismatch on `teacher_profiles.subject_expertise` (`TEXT[]`) and `teacher_interventions.weak_concept_ids` (`UUID[]`). | SQLAlchemy models used `JSONType` (`JSONB`) for columns declared as `TEXT[]` / `UUID[]` in `0001_initial_schema.sql`; SQLite tests masked the bug. | Updated [core.py](file:///c:/Client/PERC/apps/backend/app/models/core.py) with `TextArrayType` (`PG_ARRAY(Text())`) and `UUIDArrayType` (`PG_ARRAY(PG_UUID(as_uuid=False))`) via `with_variant(..., "postgresql")` keeping SQLite JSON compatibility. |
| **Medium (Performance)** | Question Bank Seeding | `initialize-cbse-10-questions` timed out (`ReadTimeout`) over remote Supabase pooler. | ~90 sequential per-question DB round-trips. | Refactored [question_seed_service.py](file:///c:/Client/PERC/apps/backend/app/services/question_seed_service.py) to preload subjects/chapters/concepts/existing questions in bulk before insert. |
| **Medium (Test Isolation)** | Pytest Environment Leak | Configuring live `apps/backend/.env` caused 6 SQLite unit tests (`test_day1`, `test_day2`, `test_day4`, `test_day5`, `test_day6`) to load live `SUPABASE_URL`/`SUPABASE_JWT_AUDIENCE` via Pydantic `Settings`. | Test `Settings(...)` constructors omitted `_env_file=None`. | Added `_env_file=None` to `Settings(...)` in `test_day1_foundation.py`–`test_day6_integration.py`. |

---

## 4. Secret & Git Hygiene Verification

- Checked `git ls-files "*env*"`: only `.env.example` templates and Vite/NativeWind `.d.ts` files are tracked; `.gitignore` ignores `.env`, `.env.local`, and `.env.*.local`.
- All local `.env` URLs (`apps/backend/.env`, `apps/admin/.env`, `apps/mobile/.env`) point to `https://ldxswkcqmxomyifqnwyl.supabase.co`; frontend `.env` files contain only the public URL and publishable key (no secret/service-role key or DB password).
- Temporary Day 7 verification accounts (`@perc-verify.test`), test classes, and test storage objects were cleaned from live Supabase (`0` rows left in `public.users` and `auth.users`).

---

## 5. Remaining Limitations & Next Recommendations

1. **Simulated Delivery Channels:** WhatsApp Business delivery and Firebase Cloud Messaging (FCM) push notifications remain architectural/in-app simulations for the prototype; no external WhatsApp/FCM credentials were configured.
2. **Onboarding Password Reset Flow:** `provision_supabase_auth_user` creates Supabase Auth users with a random temporary password and `email_confirm=True`; before external rollout, integrate Supabase Auth invite/password-recovery emails so newly created teachers, students, and parents can set their own passwords on first sign-in.
3. **UI End-to-End & Physical Device Testing:** Phase 6 verified Admin `tsc -b && vite build`, Mobile `tsc --noEmit`, and Android Expo Metro bundle export (`.hbc`), while live browser click-through (Admin web) and on-device Android APK execution against a deployed backend URL were not executed in this automated run.
4. **SQLite vs. PostgreSQL CI Parity:** Unit tests in `apps/backend/tests/` run on SQLite for speed. Keeping a PostgreSQL integration test job in CI is recommended so dialect differences (such as `ARRAY` vs `JSONB`) cannot regress unnoticed.
