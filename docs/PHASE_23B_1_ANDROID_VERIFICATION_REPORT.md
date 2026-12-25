# PERC — Phase 23B.1: Pixel 7 Runtime Verification & Assessment Performance

**Final Readiness Decision:** **NOT VERIFIED — DEVICE OR ENVIRONMENT BLOCKER**

*Backend assessment performance fixes were implemented and verified locally (39/39 pytest, Mobile typecheck, Expo Android export). Interactive Pixel 7 runtime verification, Logcat capture, and controlled ErrorBoundary render testing could not be executed because no emulator or physical device was running/attached.*

---

## 1. Android Emulator Availability & Device Details

| Check | Result |
|---|---|
| Android SDK (`%LOCALAPPDATA%\Android\Sdk`) | **Present** (`SDK_EXISTS=True`) |
| `Pixel_7` AVD (`emulator.exe -list-avds`) | **Configured** (`Pixel_7`) |
| `adb devices -l` (sandboxed) | Blocked by sandbox socket restriction (`cannot connect to daemon` on `tcp:5037`) |
| `adb devices -l` (unsandboxed) | `List of devices attached` — **0 running emulators / physical devices** |

Because no device was booted/attached, the following were **not executed on Android**:
- App launch, student login, Practice/Tests load, test opening, answer selection, manual/timer submit, duplicate tap guard, retry after recoverable network error, Logcat (`AndroidRuntime` / `ReactNativeJS`), and controlled `ErrorBoundary` render test.
- No native Android crash is claimed as fixed or reproduced.

---

## 2. Assessment SQL Profiling & Safe Bulk Optimization

Using SQLAlchemy `before_cursor_execute` statement profiling on our isolated 10-question assessment fixture (`in-memory SQLite`), we identified the exact causes of the remaining Phase 23B query overhead:

### Root Causes Identified
1. **`start_weekly_test` (86 queries — 60 queries = 70% from exposure tracking):**
   - `record_attempt_question_exposures()` looped over each `TestAttemptQuestion` and called `_get_or_create_exposure()` one by one:
     - `10× SELECT student_question_exposure`
     - `10× SAVEPOINT`
     - `10× INSERT student_question_exposure`
     - `10× RELEASE`
     - `10× UPDATE student_question_exposure`
     - `10× UPDATE test_attempt_questions`
2. **`submit_weekly_test` (61 queries):**
   - `record_answer_outcomes_exposure()` ran `10× SELECT student_question_exposure` inside a loop.
   - Remaining queries come from per-concept analytics/mastery refresh (`7× SELECT student_answers`, `6× SELECT concept_performance`, `5× SELECT student_chapter_mastery`, `5× SELECT revision_schedule`, `4× SELECT test_attempts`, `4× SELECT chapters`).
3. **`get_practice_questions`:** Also called `_serialize_public_question(db, q)` in a loop instead of `_serialize_public_questions_batch`.

### Targeted Safe Optimizations Applied
1. Added `_bulk_load_or_create_exposures()` in `apps/backend/app/services/chapter_mastery_service.py`:
   - Loads all existing `StudentQuestionExposure` rows in **1 `SELECT ... WHERE question_id IN (...)`**.
   - Bulk-inserts missing rows in **1 batched `INSERT`** inside a single `SAVEPOINT` (falls back safely on rare concurrent `IntegrityError`).
   - Preserves **100% idempotent exposure recording** (`exposure_recorded` guard), accurate marks, subjective pending review, chapter mastery calculation, 80% progression gate, 80/20 adaptive revision, and historical attempt integrity.
2. Updated both `record_attempt_question_exposures()` and `record_answer_outcomes_exposure()` to use `_bulk_load_or_create_exposures()`.
3. Updated `get_practice_questions()` in `apps/backend/app/services/assessment_service.py` to use `_serialize_public_questions_batch()`.
4. Tightened automated query bound in `apps/backend/tests/test_phase23b_runtime_stability.py` (`start_queries <= 40`, `submit_queries <= 70`).

### Before / After SQL Query Counts (10-Question Assessment, In-Memory SQLite)

| Endpoint | Pre-23B | Post-23B | **Post-23B.1** | Total Reduction |
|---|---:|---:|---:|---:|
| `POST /student/tests/{id}/start` | 95 | 86 | **32** | **-66%** (exposure: 60 → 6 batched) |
| `POST /student/tests/attempts/{id}/submit` | 92 | 61 | **52** | **-43%** (exposure SELECTs: 10 → 1) |
| `GET /student/tests/attempts/{id}` | 19 | 10 | **10** | **-47%** (skipped post-submit via `initialReview`) |
| `GET /teacher/questions` (40 qs) | 84 | 6 | **6** | **-93%** (O(1)) |
| `GET /admin/questions` (40 qs) | 82 | 4 | **4** | **-95%** (O(1)) |
| `GET /admin/overview` (4 subjects) | 17 | 11 | **11** | **-35%** (O(1)) |

*Remaining ~52 queries on `submit` are primarily `student_answers` / `concept_performance` / `revision_schedule` per-concept refresh and `student_chapter_mastery` progression checks — suitable to batch later if real Supabase staging latency warrants it.*

---

## 3. Realistic Latency Measurements (Clearly Separated)

| Measurement Environment | Endpoint | SQL Queries | Latency (ms) | Notes |
|---|---|---:|---:|---|
| **In-memory SQLite (`TestClient`)** | `GET /admin/overview` | 11 | 124.79 | Local CPU only — **not** Supabase RTT |
| **In-memory SQLite (`TestClient`)** | `GET /teacher/overview` | 7 | 40.06 | Local CPU only |
| **In-memory SQLite (`TestClient`)** | `GET /student/overview` | 8 | 30.05 | Local CPU only |
| **In-memory SQLite (`TestClient`)** | `GET /parent/overview` | 8 | 32.97 | Local CPU only |
| **In-memory SQLite (`TestClient`)** | `GET /teacher/questions` (40 qs) | 6 | 312.46 | Local CPU only |
| **In-memory SQLite (`TestClient`)** | `GET /admin/questions` (40 qs) | 4 | 41.77 | Local CPU only |
| **In-memory SQLite (`TestClient`)** | `POST /student/tests/{id}/start` | 32 | 135.20 | Down from 203.78 ms / 86 queries |
| **In-memory SQLite (`TestClient`)** | `POST /student/tests/attempts/{id}/submit` | 52 | 149.09 | Down from 188.72 ms / 61 queries |
| **In-memory SQLite (`TestClient`)** | `GET /student/tests/attempts/{id}` | 10 | 34.50 | Skipped post-submit on mobile |
| **Local FastAPI + live Supabase** | — | — | Not measured | Avoided creating unnecessary live attempts per Phase 23B.1 test-data restriction |
| **Pixel 7 Emulator → Backend** | — | — | Not measured | Blocker: 0 attached devices/emulators |

---

## 4. Modified Files

- `apps/backend/app/services/chapter_mastery_service.py` — `_bulk_load_or_create_exposures`, batched `record_attempt_question_exposures` & `record_answer_outcomes_exposure`.
- `apps/backend/app/services/assessment_service.py` — `get_practice_questions` switched to `_serialize_public_questions_batch`.
- `apps/backend/tests/test_phase23b_runtime_stability.py` — added `start_queries <= 40` assertion.

*(No changes to migrations, live Supabase data, Gemini integrations, `.env`, or production crash triggers.)*

---

## 5. Verification Results

| Check | Result |
|---|---|
| Backend `pytest` suite | **39 passed, 0 failed** (`38.50s`) |
| Mobile `npm run typecheck` | **Passed** (`0` errors) |
| Android Expo export (`dist`) | **Passed** (`2726 modules`, `5.81 MB` `.hbc`, `19.2s`) |
| Admin `tsc -b && vite build` | **Passed in Phase 23B** (`1638 modules`, `505.34 kB`; `apps/admin` unchanged in 23B.1) |
| Pixel 7 live UI + Logcat + ErrorBoundary | **Not executed** (no booted emulator/device attached) |

---

## 6. Next Steps Before Phase 23C

1. Boot `Pixel_7` AVD (or attach a physical Android device via USB debugging) and run the manual student assessment submission checklist while capturing `adb logcat -s AndroidRuntime ReactNativeJS`.
2. Confirm in a temporary dev-only render check that `ErrorBoundary` displays the fallback UI and recovers on **Try Again**, then remove the temporary trigger.
3. Once device verification passes, approve **Phase 23C** staging synchronization.

*Phase 23C has **not** been started.*
