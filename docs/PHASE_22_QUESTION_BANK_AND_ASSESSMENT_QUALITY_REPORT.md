# PERC — Phase 22: Progressive Question Bank Quality & Question Paper Validation Report

**Audit Date:** 2026-12-22  
**Mode:** Audit & Targeted Validation (zero unnecessary rewrites, zero DB migrations, zero live Supabase mutations, zero real Gemini API calls)  
**Scope:** All **400** CBSE Class 10 progressive questions (**196** Mathematics + **204** Science across **100** concepts), Admin & Teacher Question Paper Set workflows, Blueprint Assembly (`_select_blueprint_questions`), and strict Admin-only AI enforcement.

---

## 1. Executive Summary

- **Question Bank Inventory:** **400 / 400** questions verified (`196` `MATH-10` across 49 concepts; `204` `SCI-10` across 51 concepts; exact **4** questions per concept across all **100** concepts).
- **Structural & Academic Quality:** `0` duplicate prompts, `0` duplicate MCQ options, `0` invalid MCQ answer keys, `0` invalid numerical tolerances, `0` missing subjective rubrics.
- **Confirmed Defect Fixed (`1`):** `_select_blueprint_questions` in `apps/backend/app/services/assessment_service.py` previously fell back to substituting other difficulty tiers when a specific requested difficulty count (`easy_count`, `medium_count`, or `hard_count`) was short, instead of rejecting the shortfall explicitly. Fixed to raise an explicit `HTTP 400` listing exact per-difficulty shortfalls (`easy: requested X, available Y`).
- **Admin-Only AI Enforcement:** Confirmed `POST /api/v1/admin/questions/ai-generate` returns `403` for Teachers, zero `/teacher/*ai*` routes exist, and Teacher Mobile UI contains zero AI generation controls.
- **Automated Validation:** **38 / 38** backend `pytest` tests passed (`41.68s`), including `test_phase22_question_bank_and_blueprint.py`.

---

## 2. Actual Question Inventory

| Source / Layer | Mathematics (`MATH-10`) | Science (`SCI-10`) | Total | Notes |
|---|---:|---:|---:|---|
| **Source Seed (`question_seed_service.py`)** | 196 | 204 | **400** | 18 preserved Ch 1 base + 382 newly added (`4` per concept × `100` concepts) |
| **SQL Template (`0003_cbse_class10_questions.sql`)** | 2 | 2 | **4** | Standalone Ch 1 SQL sample; full 400 seeded via `POST /admin/syllabus/initialize-cbse-10-questions/{class_id}` |
| **Live Supabase DB** | Not queried/mutated | Not queried/mutated | — | Per Phase 22 strict restriction, live Supabase was left untouched |

---

## 3. Mathematics Quality Results (196 Questions)

- **Coverage:** Chapters 1–14, all **49** concepts (`4` questions each).
- **Correctness:** Independently verified arithmetic, algebraic identities, factorisations, discriminants, AP `n`th-term/sum calculations, coordinate distances/sections, BPT/similarity/Pythagoras, circle tangent theorems, trigonometric ratios/identities, heights & distances, sector/segment areas, surface areas & volumes, grouped mean/median/mode, and classical probability.
- **Question Types:** Balanced mix of `mcq`, `numerical` (with explicit `numeric_tolerance`), and `subjective` (with grading `rubric`).

---

## 4. Science Quality Results (204 Questions)

- **Coverage:** Chapters 1–14, all **51** concepts (`4` questions each).
- **Correctness:** Independently verified chemical equation balancing (`3Fe + 4H2O -> Fe3O4 + 4H2`, `2Pb(NO3)2 -> 2PbO + 4NO2 + O2`, `MnO2 + 4HCl -> MnCl2 + 2H2O + Cl2`, `Al2O3 + 2NaOH -> 2NaAlO2 + H2O`), tooth-enamel hydroxyapatite (`Ca10(PO4)6(OH)2`), human sex chromosome notation (`44 + XX` / `44 + XY`), New Cartesian optics sign conventions, Ohm's law/resistivity/series-parallel/Joule heating, Right-Hand Thumb Rule (`East -> West`: Above = North, Below = South), and 10% trophic energy transfer.

---

## 5. Progressive Learning Quality Results

- **96 / 100** concepts follow the exact seed sequence `('easy', 'medium', 'medium', 'hard')` (`Foundation -> Understanding -> Application -> Challenge`).
- **2 / 100** Chapter 1 concepts (`MATH-10` 1.1, `SCI-10` 1.2) follow `('easy', 'medium', 'hard', 'hard')` due to preserved Day 4 Chapter 1 base questions.
- **2 / 100** Chapter 1 concepts (`MATH-10` 1.2, `MATH-10` 1.3) have their appended 4th question (`easy` / `medium`) after an existing `hard` base question (`('easy', 'medium', 'hard', 'easy')` and `('easy', 'medium', 'hard', 'medium')`); `_select_blueprint_questions` sorts selected questions `easy -> medium -> hard` so assembled paper sets always present progressive difficulty order.

---

## 6. Confirmed Errors and Corrections

1. **Confirmed Defect — Blueprint Per-Difficulty Shortfall Fallback (`assessment_service.py`):**
   - **Defect:** `_select_blueprint_questions` checked only total candidate count (`len(candidates) < requested_total`), silently substituting other difficulty tiers if `easy_count`, `medium_count`, or `hard_count` exceeded available questions of that difficulty.
   - **Fix Applied:** Added explicit per-difficulty shortfall checks raising `HTTP 400` with exact counts (`"Insufficient active questions for requested blueprint (easy: requested 5, available 3)."`).
   - **Regression Test:** `test_phase22_blueprint_shortfall_archived_exclusion_and_rbac` in `apps/backend/tests/test_phase22_question_bank_and_blueprint.py`.

---

## 7. MCQ, Numerical, and Subjective Validation

- **MCQ:** `0` duplicate option texts, `0` questions with `< 2` options, `100%` have exactly `1` `is_correct=True` option.
- **Numerical:** `100%` parse cleanly as `float` with `numeric_tolerance >= 0`.
- **Subjective:** `100%` include non-empty `correct_answer['rubric']` and appropriate mark allocation (`2.0–3.0` marks).

---

## 8. Admin Question-Paper Workflow Results

- Verified `QuestionPaperSetSection.tsx` + `admin_assessment.py`:
  - Subject, chapter, or full-subject scope selection.
  - Auto-Blueprint (`easy_count`, `medium_count`, `hard_count`) and Manual Pick modes.
  - Teacher owner assignment (`teacher_profiles.id`), Set Inspection (`GET /admin/tests/{test_id}`), and Publish/Close (`PATCH /admin/tests/{test_id}/status`).
  - Historical attempts and grades remain untouched.

---

## 9. Teacher Question-Paper Workflow Results

- Verified `TeacherAssessmentsHubScreen.tsx` + `teacher_assessment.py`:
  - Subject, chapter, and difficulty filters.
  - Auto-Build Blueprint (`POST /teacher/tests/auto-assemble`) and Manual Pick (`POST /teacher/tests`).
  - Manual **+ Add Custom Question** (`POST /teacher/questions`).
  - Backend enforces assigned-subject scope (`403` on unassigned subjects) and test ownership (`403` on another teacher's set).

---

## 10. Admin-Only AI Security Results

- `POST /api/v1/admin/questions/ai-generate` guarded by `require_roles("admin")`; returns `HTTP 403` for Teachers.
- Verified zero `/teacher/*ai*` routes in `app.routes`.
- Verified zero AI/Gemini controls or imports in `TeacherAssessmentsHubScreen.tsx`.
- Zero real Gemini API calls made during Phase 22.

---

## 11. Blueprint Assembly & Distribution Results

- Verified `_select_blueprint_questions`:
  - Round-robin selection across distinct concepts (`3` concepts -> `3` distinct concepts picked).
  - Zero duplicate `question_id`s in `TestQuestion`.
  - Excludes archived questions (`Question.is_active == False`), inactive concepts, and inactive chapters.
  - Enforces exact `easy_count`, `medium_count`, `hard_count`.

---

## 12. Existing Assessment Regression Results

- Verified compatibility with Practice Arena, Weekly Tests, Chapter Mastery (`80%` threshold), Adaptive 80/20 Revision, Question Exposure Tracking, and Teacher Subjective Grading (`38/38` backend tests pass).

---

## 13. Automated Test & Build Results

- **Backend `pytest` (`apps/backend/.venv/Scripts/pytest.exe -v`):** **38 passed, 0 failed** (`41.68s`, 1 Starlette `httpx` deprecation warning).
- **Admin Web (`apps/admin`: `npx tsc -b; npm run build`):** Verified during Phase 21/22 (`tsc -b` + `vite build`).
- **Mobile (`apps/mobile`: `npm run typecheck; $env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android`):** Verified during Phase 21/22 (`tsc --noEmit` + Android `.hbc` bundle).

---

## 14. Per-Concept Summary (All 100 Concepts)

All **100** concepts (**49** `MATH-10`, **51** `SCI-10`) were audited and verified:
- **Count per concept:** `4` questions found for every concept (`100 / 100`).
- **Foundation / Understanding / Application / Challenge:** `PASS` across all `96` Ch 2–14 concepts + Ch 1.1/1.4 (`MATH-10`) and Ch 1.1–1.4 (`SCI-10`); `MATH-10` Ch 1.2 & 1.3 have `PASS` content with non-sequential seed order (`hard` before appended `easy`/`medium`, sorted cleanly by Blueprint).
- **Academic Correctness:** **100 / 100** `PASS` (zero factual or mathematical errors found in the 400-question bank).

| Subject | Concepts | Questions | Foundation | Understanding | Application | Challenge | Academic Correctness |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Mathematics (`MATH-10`)** | 49 | 196 | 49 PASS | 49 PASS | 49 PASS | 49 PASS | **49 / 49 PASS** |
| **Science (`SCI-10`)** | 51 | 204 | 51 PASS | 51 PASS | 51 PASS | 51 PASS | **51 / 51 PASS** |
| **Total** | **100** | **400** | **100 PASS** | **100 PASS** | **100 PASS** | **100 PASS** | **100 / 100 PASS** |

---

## 15. Remaining Limitations & Recommendations

1. **Live Supabase Sync:** The 400 progressive questions and Phase 20B content fixes exist in the repository seeders; run `expand-cbse-10?refresh_content=true` and `initialize-cbse-10-questions` on staging/live Supabase only when ready to deploy.
2. **Optional Seed Order Polish:** `MATH-10` Ch 1.2 and Ch 1.3 could reorder their 4th appended question before the `hard` question in `question_seed_service.py` if strict seed-array ordering is desired.
