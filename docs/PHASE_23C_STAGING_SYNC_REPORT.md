# PERC — Phase 23C: Controlled Staging Curriculum & Question Bank Synchronization Report

**Execution Date:** 2026-12-22  
**Target Supabase Project:** `ldxswkcqmxomyifqnwyl` (`ldxswkcqmxomyifqnwyl.supabase.co`)  
**CBSE Class 10 ID:** `f7ea41a5-5bbb-4580-b676-05ce943ff7fe` (`Class 10`, `CBSE`, `2026-2027`)  
**Final Staging Readiness Decision:** **STAGING SYNCHRONIZED — PASS** *(with 1 noted pre-existing duplicate prompt from 2026-12-17 left untouched, and Phase 23B.1 Pixel 7 device check still recommended prior to production)*

---

## 1. Target Project Confirmation & Strict Guardrails

- Verified configured `SUPABASE_URL` and `DATABASE_URL` both resolve to project reference **`ldxswkcqmxomyifqnwyl`**.
- **Public Tables:** `35` (unchanged).
- **Recorded `supabase_migrations.schema_migrations`:** `["0001", "0002", "0003", "0004"]` (unchanged; migration `0014` **not** applied).
- **No secrets or credentials** were logged or included in this report.
- **No unrelated SQL seeds, deletions, resets, Gemini API calls, or git commits** were executed.

---

## 2. Pre-Sync vs Post-Sync Academic Counts

| Metric | Pre-Sync | Post-Sync | Delta |
|---|---:|---:|---:|
| `classes` | 1 | 1 | 0 |
| `subjects` | 4 | 4 | 0 |
| `chapters` (all subjects) | 4 | **30** | **+26** |
| `concepts` (all subjects) | 9 | **101** | **+92** |
| `questions` (active) | 33 | **415** | **+382** |
| `questions` (archived) | 0 | **0** | 0 |
| `question_options` | 108 | **988** | **+880** |
| `tests` | 2 | 2 | 0 |
| `test_questions` | 9 | 9 | 0 |

### Breakdown by Subject (`chapters`, `concepts`, `active_questions`)

| Subject Code | Pre Chapters | Post Chapters | Pre Concepts | Post Concepts | Pre Active Qs | Post Active Qs | Source Seed Inventory |
|---|---:|---:|---:|---:|---:|---:|---:|
| `MATH-10` | 1 | **14** | 4 | **49** | 24 | **211** | 196 |
| `SCI-10` | 1 | **14** | 4 | **51** | 9 | **204** | 204 |
| `GEO-P11` *(existing custom)* | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| `HINDI-7` *(existing custom)* | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

---

## 3. Curriculum & Question Bank Synchronization Results

Executed sequentially using the exact existing Admin services behind the endpoints:

1. **Curriculum Sync** (`POST /api/v1/admin/syllabus/expand-cbse-10/{class_id}?refresh_content=true` → `expand_cbse_class10_curriculum`):
   - `subjects_created`: **0**
   - `chapters_created`: **26** (`14` Maths + `14` Science = **28** active CBSE chapters)
   - `concepts_created`: **92** (`49` Maths + `51` Science = **100** active CBSE concepts)
   - **Duration:** `1m 55s`
   - **Phase 20B content spot-checks in live DB:** **4 / 4 `true`** (`MATH-10 Ch13.1`, `SCI-10 Ch2.3`, `SCI-10 Ch8.2`, `SCI-10 Ch12.1`).

2. **Question Bank Sync** (`POST /api/v1/admin/syllabus/initialize-cbse-10-questions/{class_id}` → `seed_cbse_class10_questions`):
   - `questions_created`: **382** (`382` new + `18` existing Chapter 1 base prompts = **400 / 400** source questions represented in live DB; plus `15` existing custom/AI `MATH-10` questions preserved → **415** total active questions).
   - **Duration:** `13s`

---

## 4. Protected Student & History Data Comparison

Every single protected table had **zero row-count changes** (`protected_diffs: {}`):

| Table | Pre-Sync | Post-Sync | Delta |
|---|---:|---:|---:|
| `student_profiles` | 2 | 2 | 0 |
| `teacher_profiles` | 2 | 2 | 0 |
| `parent_profiles` | 1 | 1 | 0 |
| `student_subject_mapping` | 5 | 5 | 0 |
| `teacher_student_mapping` | 4 | 4 | 0 |
| `student_parent_mapping` | 1 | 1 | 0 |
| `test_attempts` | 22 | 22 | 0 |
| `test_attempt_questions` | 14 | 14 | 0 |
| `student_answers` | 38 | 38 | 0 |
| `student_chapter_mastery` | 5 | 5 | 0 |
| `student_question_exposure` | 11 | 11 | 0 |
| `topic_doubts` | 1 | 1 | 0 |
| `topic_doubt_messages` | 1 | 1 | 0 |
| `ai_doubt_sessions` | 1 | 1 | 0 |
| `ai_doubt_messages` | 6 | 6 | 0 |
| `notifications` | 11 | 11 | 0 |
| `concept_performance` | 3 | 3 | 0 |
| `revision_schedule` | 2 | 2 | 0 |
| `teacher_interventions` | 0 | 0 | 0 |
| `attendance` | 2 | 2 | 0 |

---

## 5. ID Preservation, Duplicate & Relationship Validation

| Check | Result |
|---|---|
| Missing pre-existing `chapters.id` | **`0`** (`[]`) |
| Missing pre-existing `concepts.id` | **`0`** (`[]`) |
| Missing pre-existing `questions.id` | **`0`** (`[]`) |
| Reactivated archived questions | **`0`** (`[]`) |
| Existing question `is_active` status changes | **`0`** (`[]`) |
| Missing source questions (out of 400) | **`0`** (`400 / 400` present) |
| Concepts with `< 4` active questions (out of 100) | **`0`** (`[]`) |
| Broken MCQ options / answer keys (`< 2` options or `≠ 1` correct) | **`0`** |
| Duplicate `(concept_id, prompt)` rows | **`1` (pre-existing — see below)** |

### Pre-Existing Duplicate Prompt Finding (Untouched)
Read-only inspection confirmed the single duplicate prompt existed **5 days prior** to Phase 23C (`2026-12-17`):
- `MATH-10` Ch 1.3 — `"Which of the following is an irrational number?"`
  - `d1d9b7ae-b86a-4c9b-a30d-a3d21e245cdb` (`created_at: 2026-12-17 08:12:38+00:00`, `is_active: true`)
  - `f1d65809-e257-49ea-943c-0d8c7838bb59` (`created_at: 2026-12-17 08:12:52+00:00`, `is_active: true`)
- Neither row was modified or deleted per Phase 23C strict rules.

---

## 6. Integration Verification Results

| Check | Command | Result |
|---|---|---|
| Backend `pytest` suite (incl. RBAC, mastery, 80/20 revision, blueprint validation, Phase 23B runtime stability) | `.\.venv\Scripts\pytest.exe -v` | **39 passed, 0 failed** (`54.13s`) |
| Admin TypeScript & production build | `npx tsc -b; npm run build` | **Passed** (`1638 modules`, `505.34 kB` JS bundle, `19.00s`) |
| Mobile TypeScript check | `npm run typecheck` | **Passed** (`0` errors) |
| Expo Android export | `$env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android` | **Passed** (`2726 modules`, `5.81 MB` `.hbc`, `17.9s`) |

---

## 7. Warnings & Remaining Follow-Ups Before Production

1. **Pre-existing duplicate prompt (`MATH-10` Ch 1.3):** Optional manual review/archive via Admin dashboard (do not physically delete if referenced by any attempt).
2. **Migration `0014`:** Still intentionally unapplied pending separate production security sign-off.
3. **Device verification (Phase 23B.1):** Re-run the student test submission flow once on the `Pixel_7` emulator or a physical Android device with Logcat enabled before production release.
4. **No commits/pushes made** during Phase 23C.
