# PERC — Day 9: Final Regression, Security Audit & Deployment Readiness

**Report Date:** 2026-12-17  
**Target Supabase Project:** `ldxswkcqmxomyifqnwyl` (`https://ldxswkcqmxomyifqnwyl.supabase.co`)  
**Scope:** Pre-Day-9 feature additions (Topic Doubt Clearance & Reminders as Notifications), full regression verification, live Supabase RLS & Storage audit, security & network resilience review, and production deployment readiness classification.

---

## 1. Pre-Day-9 Features Implemented & Verified

### 1.1 Topic Doubt Clearance (`Student -> Teacher -> Admin`)
- **Database Migration ([0007_topic_doubts.sql](file:///c:/Client/PERC/supabase/migrations/0007_topic_doubts.sql)):**
  - Created `public.topic_doubts` linking `student_id`, `subject_id`, `chapter_id`, `concept_id` (the topic), `doubt_text`, `status` (`'open' | 'answered'`), `teacher_answer`, `answered_by_teacher_id`, and `answered_at`.
  - Applied live to Supabase PostgreSQL with `ROW LEVEL SECURITY` enabled (`True`) and `6` scoped policies (`doubts_admin_all`, `doubts_student_read_own`, `doubts_student_insert_own`, `doubts_teacher_read_assigned`, `doubts_teacher_answer_assigned`, `doubts_parent_read_linked`) plus `authenticated` and `service_role` table grants.
- **Backend API & Notifications ([core.py](file:///c:/Client/PERC/apps/backend/app/models/core.py), [engagement.py](file:///c:/Client/PERC/apps/backend/app/schemas/engagement.py), [engagement_service.py](file:///c:/Client/PERC/apps/backend/app/services/engagement_service.py), [api/v1/engagement.py](file:///c:/Client/PERC/apps/backend/app/api/v1/engagement.py)):**
  - `POST /api/v1/student/doubts` & `GET /api/v1/student/doubts`: Validates student enrollment & published chapter (`403` if unenrolled, `404` if unpublished), logs the topic doubt, and sends an in-app `new_topic_doubt` notification to assigned teachers.
  - `GET /api/v1/teacher/doubts` & `POST /api/v1/teacher/doubts/{doubt_id}/answer`: Scoped to assigned students (`403` otherwise); records the teacher's answer (`status = "answered"`) and sends a `doubt_answered` notification to the student.
  - `GET /api/v1/admin/doubts`: Lists all topic doubts, statuses, and teacher answers for Admin oversight.
- **Frontend UI:**
  - **Student Mobile:** Added **Doubts** tab in [ConceptDetailScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/ConceptDetailScreen.tsx) for topic-specific doubt submission + answers, and a **Doubt Clearance** summary card in [StudentHomeScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/StudentHomeScreen.tsx).
  - **Teacher Mobile:** Added **Doubt Clearance Queue** with inline answer submission in [TeacherDashboardScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/teacher/TeacherDashboardScreen.tsx).
  - **Admin Web:** Added a **Topic Doubt Clearance** table (`Topic`, `Student`, `Doubt Clearance`, `Status`, `Teacher Answer` columns) in [PerformancePage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/PerformancePage.tsx).

### 1.2 Reminders as Notifications
- **Automated Revision Reminders ([analytics/service.py](file:///c:/Client/PERC/apps/backend/app/analytics/service.py)):** Creating a new pending weak-concept `RevisionSchedule` entry now dispatches a `revision_reminder` notification via `NotificationDispatcher.send_fcm_reminder(...)`.
- **Teacher Manual Reminders & Read Tracking ([engagement_service.py](file:///c:/Client/PERC/apps/backend/app/services/engagement_service.py), [api/v1/engagement.py](file:///c:/Client/PERC/apps/backend/app/api/v1/engagement.py)):**
  - `POST /api/v1/teacher/reminders`: Allows assigned teachers to send `teacher_reminder` notifications to a student (and `parent_reminder` to linked parents).
  - `POST /api/v1/notifications/{notification_id}/read`: Marks a notification read only if `recipient_user_id == current_user.id` (`403` otherwise).
- **Mobile UI ([NotificationsCard.tsx](file:///c:/Client/PERC/apps/mobile/src/components/NotificationsCard.tsx), [TeacherStudentDetailScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/teacher/TeacherStudentDetailScreen.tsx)):**
  - Added `<NotificationsCard />` (showing unread count, reminder/doubt/alert/report labels, and **Mark Read** action) to `StudentHomeScreen`, `TeacherDashboardScreen`, and `ParentOverviewScreen`, plus a **Send Study / Revision Reminder Notification** form in `TeacherStudentDetailScreen`.

---

## 2. Executed Tests & Verified Results (After Final Edits)

| Check | Scope & Command | Outcome | Observed Result |
| :--- | :--- | :--- | :--- |
| **Backend Automated Suite** | `apps/backend/.venv/Scripts/pytest.exe -v` | **PASS** | `15 passed, 1 warning in 15.22s` (`test_day1`–`test_day6` + new `test_day9_doubts_and_reminders.py`) |
| **Admin Web Production Build** | `apps/admin`: `npm run build` (`tsc -b && vite build`) | **PASS** | `1637` modules transformed, built cleanly in `12.94s` |
| **Mobile TypeScript Check** | `apps/mobile`: `npm run typecheck` (`tsc --noEmit`) | **PASS** | Exit code `0`, zero type errors |
| **Android Expo Bundle Export** | `apps/mobile`: `npx expo export --platform android` | **PASS** | `2722` modules bundled in `20262ms`, `.hbc` bundle (`5.71 MB`), `17` assets |
| **Live Database RLS & Schema** | PostgreSQL `pg_tables` & `pg_policies` query | **PASS** | `29 / 29` public tables have RLS enabled (`rls_disabled: []`), `55` active public policies |
| **Live Storage Restrictions** | `storage.buckets` & `storage.objects` + anon HTTP probe | **PASS** | Private bucket `learning-materials` (`public = False`), `3` scoped policies (`INSERT`, `UPDATE`, `SELECT`); anonymous read returned `400` |
| **Live Doubt + RLS End-to-End** | FastAPI `127.0.0.1:8000` (`72` routes) + PostgREST JWTs | **PASS** | Student doubt -> Teacher answer (`answered`) -> `doubt_answered` notification delivered; PostgREST `topic_doubts` allowed Student/Parent reads (`1` row) and blocked Student `PATCH` (`[]`) |
| **Git Secret Hygiene** | `git ls-files "*env*"` | **PASS** | Only `.env.example` templates and Vite/NativeWind `.d.ts` files tracked; no `.env` committed |

### Existing Test Coverage Summary
- `tests/test_day1_foundation.py` (3 tests): `/health`, auth requirement, role isolation & overviews.
- `tests/test_day2_academic.py` (2 tests): JWT `aud` validation, Class 10 syllabus init, RBAC allocations.
- `tests/test_day3_learning.py` (2 tests): Structured concept content/navigation, teacher upload permissions & extension checks.
- `tests/test_day4_assessments.py` (2 tests): Practice zero-answer-leakage evaluation, Weekly Test auto + subjective grading lifecycle.
- `tests/test_day5_analytics.py` (3 tests): Multi-factor mastery edges, recommendation diversity/non-repetition, weak-concept end-to-end lifecycle & role isolation.
- `tests/test_day6_integration.py` (2 tests): Zero-attempt/subjective-only/improvement-vs-decline/single-pool analytics edge cases, full 4-role end-to-end journey (`403` unlinked parent isolation).
- `tests/test_day9_doubts_and_reminders.py` (1 test): Enrolment `403` check, topic doubt submission + teacher notification, unassigned teacher `403`, teacher answer + student notification + Admin listing, teacher reminder dispatch, and cross-user notification read `403`.

*Note: All `15` backend tests run against isolated in-memory SQLite (`Settings(_env_file=None, ...)`), while live PostgreSQL/Supabase behavior was validated separately via direct live queries and Day 7/Day 9 live API probes.*

---

## 3. Security, Environment & Resilience Audit Findings

### 3.1 Authentication, JWT & Session Handling
- **JWKS & Algorithm Enforcement ([security.py](file:///c:/Client/PERC/apps/backend/app/core/security.py)):** Enforces `ES256`/`RS256` JWKS signature verification, `aud = authenticated`, exact `issuer` matching (`{SUPABASE_URL}/auth/v1`), and blocks `HS256` unless explicitly overridden (`SUPABASE_ALLOW_HS256=false`).
- **Session Persistence:** Admin Web (`supabase.auth.getSession()`) and Mobile (`AsyncStorage` with `persistSession: true`, `autoRefreshToken: true`) maintain sessions across reloads/restarts and re-verify role identity via `/api/v1/auth/me`.
- **Gap — Password Recovery & Invite Flow:** Neither [LoginPage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/LoginPage.tsx) nor [LoginScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/auth/LoginScreen.tsx) provides a "Forgot Password" (`resetPasswordForEmail`) action, and [auth_provisioning.py](file:///c:/Client/PERC/apps/backend/app/services/auth_provisioning.py#L35-L41) assigns random temporary passwords to Admin-created users rather than sending invite/setup links.

### 3.2 Production HTTPS, CORS, Environment & Application Logs
- **Backend Database Connection:** Connected cleanly to Supabase pooler (`aws-1-ap-northeast-1.pooler.supabase.com:5432`).
- **HTTP vs HTTPS:** `apps/admin/.env` (`VITE_API_BASE_URL=http://localhost:8000/api/v1`) and `apps/mobile/.env` (`EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000/api/v1`) target local plaintext HTTP endpoints, and `apps/backend/.env` `CORS_ORIGINS` (`http://localhost:5173,http://localhost:8081,http://localhost:19006`) lacks any deployed HTTPS frontend origin. Android release builds (`usesCleartextTraffic=false` default on Android 9+) will fail if pointed at an `http://` URL instead of HTTPS.
- **Application Logs:** Checked running Vite Admin dev server (`task-969` — clean HMR updates, only routine Tailwind ESM/Fast Refresh warnings, zero uncaught errors) and live FastAPI port `8000` (`72` routes loaded cleanly).

### 3.3 Android Navigation, Restart & Network Failure Handling
- **Navigation & Restart:** `RootNavigator` routes cleanly between `LoginScreen`, `StudentTabs`, `TeacherTabs`, and `ParentTabs`; Mobile rejects `admin` accounts cleanly with a directive to use the Admin Web Dashboard.
- **Verified Fix Applied During Audit ([apps/mobile/src/api/client.ts](file:///c:/Client/PERC/apps/mobile/src/api/client.ts#L492-L535)):** Added a `15000ms` `AbortController` request timeout and explicit network/timeout error messages (`"Request timed out..."` / `"Network error: Unable to reach the PERC server."`) so offline requests do not hang indefinitely.
- **Remaining Resilience Gap:** In [apps/mobile/src/context/AuthContext.tsx](file:///c:/Client/PERC/apps/mobile/src/context/AuthContext.tsx#L48-L51), a transient network failure during app-restart `fetchCurrentSession()` sets `user = null`, dropping the user onto `LoginScreen` without a one-tap "Retry Connection" button (though the Supabase session remains stored in `AsyncStorage`). Additionally, [apps/admin/src/api/client.ts](file:///c:/Client/PERC/apps/admin/src/api/client.ts#L176-L207) still lacks a fetch `AbortController` timeout.

### 3.4 Incomplete / Simulated Features
- **Push Notifications (FCM):** Simulated only (`delivery_mode = "fcm_simulated"` in [notifications.py](file:///c:/Client/PERC/apps/backend/app/automation/notifications.py#L43-L66)); no Firebase Admin SDK dispatch or mobile Expo push token registration exists yet.
- **WhatsApp Business Integration:** Simulated only (`whatsapp_sim_status = "simulated_sent"` in `weekly_reports` and `notifications`); no WhatsApp Cloud API integration exists.
- **Platform Settings Page:** `/settings` in [App.tsx](file:///c:/Client/PERC/apps/admin/src/App.tsx#L39-L47) still renders `<PlaceholderSectionPage>` instead of editable threshold/channel configuration.
- **Scheduled Background Jobs:** Exam reminder & weekly report triggers (`POST /api/v1/admin/automation/exam-reminders`, `POST /api/v1/admin/reports/generate-weekly`) are API-invoked; no production cron scheduler is attached yet.

---

## 4. Prioritized Deployment Blockers & Outstanding Issues

| Severity | Issue | Location / Impact | Recommended Fix |
| :--- | :--- | :--- | :--- |
| **Critical** | **No Deployed HTTPS Backend or Production CORS Origins** | `apps/admin/.env`, `apps/mobile/.env`, `apps/backend/.env` target `http://localhost:8000` / `http://10.0.2.2:8000`; Android release APKs block cleartext HTTP by default. | Deploy FastAPI behind TLS/HTTPS, set `CORS_ORIGINS` to deployed Admin Web origin(s), and update `VITE_API_BASE_URL` & `EXPO_PUBLIC_API_BASE_URL` to HTTPS before release builds. |
| **Critical** | **No Password Recovery or First-Login Invite Flow** | [auth_provisioning.py](file:///c:/Client/PERC/apps/backend/app/services/auth_provisioning.py), `LoginPage.tsx`, `LoginScreen.tsx` assign random passwords to Admin-created users without recovery/invite links. | Implement Supabase `inviteUserByEmail` / `resetPasswordForEmail` + "Forgot Password" links on both login screens before onboarding real users. |
| **High** | **No Production Cron Scheduler for Automated Jobs** | Weekly reports & exam reminders rely on manual admin POST triggers. | Schedule `/admin/reports/generate-weekly` and `/admin/automation/exam-reminders` via Supabase pg_cron, GitHub Actions, or platform worker cron with service auth. |
| **High** | **Simulated FCM & WhatsApp Delivery Only** | Push alerts and parent WhatsApp messages only persist in `public.notifications` (`fcm_simulated`, `whatsapp_sim`). | Wire Firebase Cloud Messaging (device token storage + FCM HTTP v1) and WhatsApp Cloud API if external delivery is required at launch. |
| **Medium** | **Admin `/settings` Route Is a Placeholder** | [App.tsx](file:///c:/Client/PERC/apps/admin/src/App.tsx#L39-L47) renders `PlaceholderSectionPage`. | Implement persisted institutional settings (mastery thresholds, minimum attempts, reminder cadence). |
| **Medium** | **Mobile Offline Startup UX & Admin Fetch Timeout** | `AuthContext.tsx` shows `LoginScreen` on startup `/auth/me` network failure without a Retry button; `apps/admin/src/api/client.ts` has no fetch timeout. | Add a "Retry Session" state when a persisted session fails `/auth/me` due to network error, and add `AbortController` timeout to Admin `apiRequest`. |
| **Low** | **SQLite Unit Test Parity & Minor Test Cleanup** | Pytest suite runs on SQLite; Starlette `TestClient` deprecation warning in pytest output; test `topic_doubts` sample row from Day 9 verification remains in dev DB alongside `student@gmail.com`/`teacher@gmail.com`/`parent@gmail.com`. | Keep a Postgres-backed CI integration step before releases; no production impact. |

---

## 5. Final Deployment Readiness Assessment

- **Development & Prototype / Emulator Demo Readiness:** **READY** — All `15/15` automated backend tests pass, Admin Web production build and Mobile Android Expo export succeed, `29/29` database tables enforce RLS with private Storage scoping, and the full Student–Teacher–Parent–Admin workflow (now including **Topic Doubt Clearance** and **Reminders as Notifications**) works live against Supabase.
- **Public Production Launch Readiness:** **BLOCKED (Conditional on Critical Items Above)** — Specifically blocked until (1) FastAPI and Admin Web are deployed behind **HTTPS** with updated production `CORS_ORIGINS` and `EXPO_PUBLIC_API_BASE_URL` / `VITE_API_BASE_URL`, and (2) real **user invite / password-recovery** flows replace temporary random passwords.

---

## 6. Recommended Next Actions
1. **Deploy FastAPI + Admin Web over HTTPS**, configure `CORS_ORIGINS`, and rebuild the Android APK (`eas build` / release build) pointing to the HTTPS API URL.
2. **Add Onboarding Invites & Forgot-Password Flow** using Supabase Auth recovery/invite APIs.
3. **Replace `/settings` placeholder** and attach a scheduled cron trigger for weekly reports and exam reminders.
4. **Integrate real FCM device push tokens** (and WhatsApp Business API when credentials are ready) in place of the current `NotificationDispatcher` simulations.
