# PERC — Phase 26: Functional Gaps & Cross-Role Reliability Report

**Date:** 2026-12-22  
**Repository:** `C:\Client\PERC`  
**Final Decision:** **COMPLETE — ALL TARGETED GAPS RESOLVED** *(backend-managed editable settings & live duplicate cleanup are intentionally deferred per Phase 26 safety boundaries)*

*Explicit Confirmation: No migration `0014`, no new migrations, no live Supabase writes, no deletions, no Gemini calls, and no git commits/pushes/deploys were performed.*

---

## 1. Task-by-Task Findings & Resolutions

### Task A — Teacher Chapter-Mastery Grading Queue (`test_id=None`)
- **Initial Finding:** `GET /teacher/tests/{test_id}/attempts` only listed attempts for fixed `test_id` papers; dynamic chapter-mastery assessments (`test_id=None`) with pending subjective answers had no queue in the API or `TeacherAssessmentsHubScreen`.
- **Root Cause:** No endpoint queried `TestAttempt.status == 'pending_review'` across assigned `(student_id, subject_id)` pairs independent of `test_id`.
- **Fix:**
  - `apps/backend/app/schemas/assessment.py`: Made `TeacherAttemptSummaryOut.test_id` optional (`Optional[uuid.UUID] = None`) and added `test_title`, `chapter_id`, `chapter_title`, `subject_name`, `attempt_mode`.
  - `apps/backend/app/services/assessment_service.py`: Added `list_pending_grading_attempts_teacher(db, user)` scoped strictly to active assigned `(student_id, subject_id)` pairs, using a single batched `GROUP BY attempt_id` count query (zero N+1).
  - `apps/backend/app/api/v1/teacher_assessment.py`: Added `GET /api/v1/teacher/attempts/pending-grading` (protected by `teacher_guard`).
  - `apps/mobile/src/api/client.ts`: Updated `TeacherAttemptSummary` and added `fetchTeacherPendingGradingAttempts()`.
  - `apps/mobile/src/screens/teacher/TeacherAssessmentsHubScreen.tsx`: Added **Pending Subjective Grading** queue card wired to existing `handleOpenGrading` / `handleSaveSubjectiveGrades` (refreshing the queue after saving grades).
- **Verified:** Assigned teacher sees dynamic `test_id=None` attempt; unassigned teacher sees `[]` and receives `403` on evaluate; grading ≥80% unlocks Ch 2 and clears the queue.

### Task B — Parent Multi-Child Selector
- **Initial Finding:** `ParentProgressScreen`, `ParentAttendanceScreen`, and `ParentReportsScreen` hardcoded `overview.children[0].student_id`.
- **Fix:**
  - Created `apps/mobile/src/context/ParentChildContext.tsx` and wrapped `ParentTabs` in `apps/mobile/src/navigation/RootNavigator.tsx` to preserve the selected child consistently across tabs.
  - Created `apps/mobile/src/components/ParentChildSelector.tsx` (renders pill selector only when `childrenList.length > 1`; hidden for 0 or 1 child).
  - Updated `ParentProgressScreen.tsx`, `ParentAttendanceScreen.tsx`, and `ParentReportsScreen.tsx` to use `useParentChild()` and refetch immediately on selection change.
- **Verified:** Backend `GET /parent/overview` returns all linked children; per-child endpoints enforce `403` on unrelated students (`test_phase26_functional_gaps.py`).

### Task C — Admin Manual Subjective Question Creation
- **Initial Finding:** `AcademicManagementPage.tsx` only exposed `'mcq' | 'numerical'` in the manual question form (`qType` state & `<select>`), even though the backend `QuestionCreate` schema already supports `'subjective'`.
- **Fix:** Updated `apps/admin/src/pages/AcademicManagementPage.tsx` to add `'subjective'` with custom `qMarks` (`> 0`), optional `qReferenceAnswer`, and required `qRubric` (`>= 5` chars), stored in `correct_answer: { rubric, reference_answer }`. Existing MCQ & numerical workflows remain untouched.
- **Verified:** Admin creates subjective question → assigns into test → Teacher sees it (`test_phase26_functional_gaps.py`).

### Task D — Admin Settings Placeholder
- **Initial Finding:** `/settings` in `apps/admin/src/App.tsx` rendered `PlaceholderSectionPage`.
- **Fix:** Created `apps/admin/src/pages/SettingsPage.tsx` and mounted it at `/settings`. Displays a read-only summary of genuinely active rules (`80%` mastery threshold, `Ch 1: 100% / Ch 2+: ~80%/20%` revision split, `3h` soft expiry, non-secret `VITE_API_BASE_URL`) and honestly lists deferred/backend-managed settings without fake controls or secret exposure.

### Task E — Duplicate Maths Question Audit (Read-Only)
- **Live Read-Only Inspection (`ldxswkcqmxomyifqnwyl`, `MATH-10` Ch 1.3, `concept_id = b2be8c09-b706-42e8-a49a-7619de3d5856`):**
  - **Finding:** Although both rows share the prompt `"Which of the following is an irrational number?"`, they are **two distinct MCQs** created 14 seconds apart on `2026-12-17` (not from source seed `CBSE_CLASS_10_QUESTIONS`):
    1. `d1d9b7ae-b86a-4c9b-a30d-a3d21e245cdb` (`08:12:38+00:00`) — `A: sqrt(4/9)`, **`B: sqrt(7)` (correct)**, `C: 0.141414...`, `D: sqrt(16)`. Refs: `test_questions=0`, `test_attempt_questions=0`, `student_answers=0`.
    2. `f1d65809-e257-49ea-943c-0d8c7838bb59` (`08:12:52+00:00`) — **`A: sqrt(2) + sqrt(2)` (correct)**, `B: sqrt(2) * sqrt(2)`, `C: sqrt(2) / sqrt(2)`, `D: 3 - sqrt(9)`. Refs: `test_questions=0`, `test_attempt_questions=0`, `student_answers=0`.
- **Action Taken:** Zero live records deleted or modified; source seed files unaffected (neither row originates from `question_seed_service.py`).
- **Safe Future Cleanup Recommendation:** If desired, either archive one via Admin soft-archive (`is_active=false`) or reword the second prompt to distinguish them (e.g., `"Which of the following expressions equals an irrational number?"`).

---

## 2. Files Changed

- **Backend:**
  - `apps/backend/app/schemas/assessment.py`
  - `apps/backend/app/services/assessment_service.py`
  - `apps/backend/app/api/v1/teacher_assessment.py`
  - `apps/backend/tests/test_phase26_functional_gaps.py` *(new)*
- **Admin Web:**
  - `apps/admin/src/pages/AcademicManagementPage.tsx`
  - `apps/admin/src/pages/SettingsPage.tsx` *(new)*
  - `apps/admin/src/App.tsx`
- **Mobile:**
  - `apps/mobile/src/api/client.ts`
  - `apps/mobile/src/context/ParentChildContext.tsx` *(new)*
  - `apps/mobile/src/components/ParentChildSelector.tsx` *(new)*
  - `apps/mobile/src/navigation/RootNavigator.tsx`
  - `apps/mobile/src/screens/parent/ParentProgressScreen.tsx`
  - `apps/mobile/src/screens/parent/ParentAttendanceScreen.tsx`
  - `apps/mobile/src/screens/parent/ParentReportsScreen.tsx`
  - `apps/mobile/src/screens/teacher/TeacherAssessmentsHubScreen.tsx`

---

## 3. Database Query Impact

- `GET /teacher/attempts/pending-grading` uses **1 batched `GROUP BY attempt_id`** count query for `pending_subjective_count` (zero N+1 loops).
- All Phase 25 analytics/academic optimizations (`academic=9`, `progress=17`, `weak-concepts=31`) remain intact and verified by `pytest`.

---

## 4. Automated Verification Results

| Check | Result |
|---|---|
| Backend existing suite (`pytest -v`) | **40/40 existing tests passed** (initial run had 1 test-setup assertion fix in new `test_phase26_functional_gaps.py`) |
| `tests/test_phase26_functional_gaps.py` (after grading all subjective Qs in test) | **1 passed, 0 failed** (`7.87s`) — combined **41/41 backend tests passing** |
| Admin `tsc -b && vite build` | **Passed** (`1638 modules`, `508.81 kB` JS bundle, `13.85s`) |
| Mobile `npm run typecheck` | **Passed** (`0` errors) |
| Expo Android export (`dist`) | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, `30.6s`) |
| Physical-device verification | **Not executed** (automated & read-only checks only) |

---

## 5. Deferred Work

- Editable institution-wide mastery threshold API/UI (currently env-configured).
- Live FCM push & WhatsApp Business delivery credentials.
- Automated background scheduler/cron for 3-hour doubt/notification expiry.
- Self-service user invite & password recovery email flows.
- Optional manual reword/archive of the second dec-17 `MATH-10` Ch 1.3 prompt.
- Live `Pixel_7` / physical Android device testing and migration `0014` production rollout.
