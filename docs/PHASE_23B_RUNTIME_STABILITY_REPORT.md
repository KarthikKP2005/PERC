# PERC — Phase 23B: Runtime Stability, Test Submission Reliability & Performance Optimization

**Status:** COMPLETE (local verification passed; ready for Phase 23C staging sync approval)  
**Scope:** Targeted stability, navigation, error-boundary, and real SQL N+1 query fixes.  
**Restrictions honored:** No curriculum expansion, no 400-question seeding, no migrations (incl. `0014`), no live/staging Supabase writes, no Gemini API calls, no secret exposure, no git commit/push/deploy.

---

## 1. Confirmed Root Causes & Findings

### A. Test Submission & Mobile Exit / Recovery Risks
1. **No Global React ErrorBoundary (`apps/mobile/App.tsx`):** Any unhandled JS render error in Android immediately exited the app instead of showing a fallback recovery screen.
2. **Duplicate Submit Race Condition (`WeeklyTestRunnerScreen.tsx`):** `handleSubmit` guarded only with React state (`submitting`) instead of a synchronous `submittingRef.current`. Rapid double-taps or timer auto-submit firing alongside manual tap could send duplicate `POST /student/tests/attempts/{id}/submit` requests (second call returns HTTP `409`).
3. **Opaque HTTP Errors (`apps/mobile/src/api/client.ts`):** `apiRequest` threw a plain `Error` without the HTTP `status` code, preventing callers from cleanly distinguishing HTTP `409` ("already submitted") from network/server failures.
4. **Missing Unmount & Bounds Guards (`WeeklyTestRunnerScreen.tsx`):** No `isMountedRef` guard before `setError` / `setSubmitting` / `navigation.replace('TestResult', ...)` after `await`, and no bounds check on `attempt.questions[currentIdx]`.
5. **Redundant Double Round-Trip After Submit (`WeeklyTestRunnerScreen.tsx` → `TestResultScreen.tsx`):** `POST /student/tests/attempts/{id}/submit` already returned the full `TestAttemptReview` payload, yet it was discarded and `TestResultScreen` immediately fired another `GET /student/tests/attempts/{id}` request (adding extra latency and 10–19 SQL queries right after submission).
6. **Missing Return Navigation (`TestResultScreen.tsx`):** Result view had no explicit "Back to Practice & Tests" recovery button.
7. **Unbounded Fan-Out on Practice Tab Focus (`PracticeHomeScreen.tsx`):** Every tab focus refetched `fetchStudentChapterDetail(ch.id)` for every unlocked chapter (scales to 28+ HTTP requests on full CBSE Class 10 syllabus).

> **Honest Native Crash Note:** No Android emulator/device Logcat session was attached during this run, so a device-specific native Android crash (e.g., OEM/memory/gesture crash) could **not** be reproduced via Logcat. All confirmed JS/React lifecycle, race-condition, error-handling, and backend latency/round-trip issues were fixed and verified via TypeScript, Expo Android bundle export, and automated backend tests.

### B. Backend N+1 SQL Query Bottlenecks (Real Fetching Slowness)
Measured directly using SQLAlchemy `before_cursor_execute` listener on a realistic fixture (4 subjects, 4 Math chapters, 20 concepts, 40 MCQs, 10-question assessment):
1. **`_serialize_staff_question` (`assessment_service.py`):** Ran 2 queries per question (`SELECT QuestionOption` + `SELECT Subject/Chapter/Concept`). On 40 questions: **84 queries** (`teacher`) / **82 queries** (`admin`). At 400 questions, this scales to **~800+ sequential round trips** over remote Supabase pooler (`ap-northeast-1`).
2. **`submit_weekly_test` (`assessment_service.py`):** Ran per-question `Question`, `Concept`, and `QuestionOption` lookups inside the answer loop (**92 queries** for 10 questions).
3. **`_build_attempt_review` (`assessment_service.py`):** Ran a per-question `SELECT QuestionOption` lookup (**19 queries** for 10 questions).
4. **`start_weekly_test` & `start_chapter_assessment` (`assessment_service.py`):** Called `_serialize_public_question` in a loop (**95 queries** for 10 questions).
5. **`get_admin_overview` (`dashboard_service.py`):** Ran 2 `COUNT` queries per active subject inside a loop (**17 queries** for 4 subjects; grows linearly with subject count).

---

## 2. Exact Files & Functions Modified

| File | Function / Component | Change |
|---|---|---|
| `apps/backend/app/services/dashboard_service.py` | `get_admin_overview` | Replaced per-subject loop `COUNT` queries with two `GROUP BY subject_id` aggregate queries. |
| `apps/backend/app/services/assessment_service.py` | `_serialize_staff_questions_batch`, `_serialize_public_questions_batch`, `list_questions_admin`, `list_questions_teacher`, `start_weekly_test`, `start_chapter_assessment`, `_evaluate_single_answer`, `submit_weekly_test`, `_build_attempt_review` | Batch-loaded `Question`, `Concept`, `QuestionOption`, and curriculum metadata with `IN (...)` queries; removed per-question query loops. |
| `apps/mobile/src/components/ErrorBoundary.tsx` | `ErrorBoundary` (new) | React ErrorBoundary with safe fallback UI and "Try Again" recovery button. |
| `apps/mobile/App.tsx` | `App` | Wrapped `AuthProvider` / `RootNavigator` in `ErrorBoundary`. |
| `apps/mobile/src/api/client.ts` | `ApiError`, `apiRequest` | Preserved HTTP `status` on non-OK responses while staying backward-compatible with `Error`. |
| `apps/mobile/src/navigation/PracticeStackNavigator.tsx` | `PracticeStackParamList` | Added optional `initialReview?: TestAttemptReview` param to `TestResult`. |
| `apps/mobile/src/screens/student/WeeklyTestRunnerScreen.tsx` | `WeeklyTestRunnerScreen` | Added `submittingRef`, `isMountedRef`, bounds check `safeIdx`, graceful HTTP `409` redirect to `TestResult`, `initialReview` handoff, and inline Retry Submit button. |
| `apps/mobile/src/screens/student/TestResultScreen.tsx` | `TestResultScreen` | Renders `initialReview` immediately (skips redundant `GET` after submit), falls back to API fetch on History/Review navigation, and adds "← Back to Practice & Tests" button. |
| `apps/mobile/src/screens/student/PracticeHomeScreen.tsx` | `PracticeHomeScreen` | Caches fetched chapter concept lists in `conceptsCacheRef` across tab focuses (refetches only missing chapters unless `forceRefresh = true` on Retry). |
| `apps/backend/tests/test_phase23b_runtime_stability.py` | `test_phase23b_submit_flow_duplicate_409_and_query_bounds` (new) | Automated regression test for submit flow, RBAC `403`, duplicate submit `409`, chapter unlock, and SQL query-count bounds. |

---

## 3. Before / After Test Submission Flow

- **Before:** Manual/timer submit → `POST /submit` (no sync ref lock; 92 SQL queries) → discard response → `navigation.replace('TestResult', { attemptId })` → second HTTP round trip `GET /attempts/{id}` (19 SQL queries). Duplicate submit or JS error could trap user or crash app.
- **After:** Manual/timer submit guarded by `submittingRef` + `isMountedRef` → `POST /submit` (61 SQL queries, batched) → HTTP `409` redirects cleanly to `TestResult`; failure preserves answers with inline Retry → `navigation.replace('TestResult', { attemptId, initialReview: result })` → instant render (0 extra round trips). Unhandled JS render exceptions are caught by `ErrorBoundary`.

---

## 4. Performance Measurements (SQL Query Counts & Local SQLite Timing)

Measured identically before and after via `bench_phase23b.py` (in-memory SQLite; real wall-clock savings over remote Supabase pooler with ~50–150 ms RTT per query are dramatically larger):

| Endpoint | Before Queries | After Queries | Query Reduction | Before (ms) | After (ms) |
|---|---:|---:|---:|---:|---:|
| `GET /admin/overview` (4 subjects) | 17 | **11** | **-35%** (O(1)) | 160.73 | 157.43 |
| `GET /teacher/overview` | 7 | **7** | 0% | 45.36 | 49.73 |
| `GET /student/overview` | 8 | **8** | 0% | 41.35 | 42.04 |
| `GET /parent/overview` | 8 | **8** | 0% | 46.17 | 47.33 |
| `GET /teacher/questions` (40 qs) | 84 | **6** | **-93%** (O(1)) | 310.09 | 245.53 |
| `GET /admin/questions` (40 qs) | 82 | **4** | **-95%** (O(1)) | 124.09 | 47.41 |
| `POST /student/tests/{id}/start` (10 qs) | 95 | **86** | **-9%** | 193.62 | 203.78 |
| `POST /student/tests/attempts/{id}/submit` (10 qs) | 92 | **61** | **-34%** | 202.13 | 188.72 |
| `GET /student/tests/attempts/{id}` (10 qs) | 19 | **10** | **-47%** (skipped post-submit) | 53.25 | 38.43 |

*No artificial timeout increases or extra spinners were used to mask latency.*

---

## 5. Verification & Regression Results

| Check | Command | Result |
|---|---|---|
| Backend `pytest` suite | `.\.venv\Scripts\pytest.exe -v` | **39 passed, 0 failed** (`43.53s`) |
| Admin typecheck & build | `npx tsc -b; npm run build` | **Passed** (`1638 modules`, `505.34 kB` JS bundle, `17.08s`) |
| Mobile TypeScript check | `npm run typecheck` | **Passed** (`0` errors) |
| Android Expo bundle export | `$env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android` | **Passed** (`2726 modules`, `5.81 MB` `.hbc`) |

All cross-role tests (Admin, Teacher, Student, Parent, RBAC `403`, chapter progression gate, adaptive 80/20 revision, doubt threads, AI mocks, and archive/restore) passed with no regressions.

---

## 6. Remaining Issues & Staging Readiness

| Area | Status | Notes |
|---|---|---|
| Native Android Logcat crash check | **Pending device run** | No emulator/device attached in this session; re-test submit flow on device/emulator before production. |
| `start_weekly_test` / `submit_weekly_test` exposure tracking | **Acceptable for staging** | Remaining ~60–86 queries are per-question exposure/mastery writes; can be bulk-upserted later if needed. |
| Readiness for Phase 23C staging sync | **READY (awaiting approval)** | All local stability, navigation, and N+1 blockers resolved. Phase 23C has **not** been started. |

### Summary Table

| Issue | Before | After | Status |
|---|---|---|---|
| Test submit exit / unhandled JS crash | No `ErrorBoundary`, no `isMountedRef` / `safeIdx` | `ErrorBoundary` + lifecycle & bounds guards | Fixed (JS layer); device Logcat check pending |
| Duplicate submit / HTTP `409` handling | React state only, opaque `Error` | Sync `submittingRef` + `ApiError` HTTP `409` redirect | Fixed & tested |
| Post-submit latency | Extra `GET /attempts/{id}` round trip (19 queries) | `initialReview` passed directly (0 extra round trips) | Fixed & verified |
| Question list N+1 slowness | 82–84 SQL queries for 40 qs (800+ for 400 qs) | **4–6 SQL queries** (constant O(1)) | Fixed & benchmarked |
| Admin overview N+1 slowness | 17 SQL queries (2 per subject) | **11 SQL queries** (`GROUP BY`, constant O(1)) | Fixed & benchmarked |
| Practice tab focus fan-out | Refetched every unlocked chapter detail on every focus | Cached `conceptsCacheRef`, fetches only missing chapters | Fixed & typechecked |
