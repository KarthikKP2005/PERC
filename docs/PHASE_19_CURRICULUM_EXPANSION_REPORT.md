# PERC — Phase 19: CBSE Class 10 Maths & Science Curriculum Expansion Report

**Date:** 2026-12-18  
**Repository:** `C:\Client\PERC`

---

## 1. Existing Curriculum Structure Discovered

Inspection of `apps/backend/app/models/core.py`, `supabase/seed/0002_cbse_class10_syllabus.sql`, `apps/backend/app/services/syllabus_seed_service.py`, and read-only metadata inspection of live Supabase PostgreSQL established:
- **Database Hierarchy:** `classes` -> `subjects` (`class_id`, `code` unique per class) -> `chapters` (`subject_id`, `chapter_number` unique per subject, `title`, `glimpse`, `learning_objectives` JSONB, `is_published`, `is_active`) -> `concepts` (`chapter_id`, `order_index` unique per chapter, structured `simple_explanation`, `detailed_explanation`, `examples`, `formulas_definitions`, `quick_revision_notes`, `syllabus_status`, `is_active`).
- **Live Class & Subjects:** `Class 10` (`board = 'CBSE'`, `academic_year = '2026-2027'`), `Mathematics` (`MATH-10`), and `Science` (`SCI-10`) (plus two unrelated custom subjects left untouched).

---

## 2. Chapters Already Present (Preserved Untouched)

1. **`MATH-10` Chapter 1 — `Real Numbers`:**
   - Existing ID (`57b44cdc-6c6c-4dc2-8536-02d54197fb7d` in live DB) and all 4 concepts preserved untouched:
     1. `Fundamental Theorem of Arithmetic` (`active`)
     2. `HCF and LCM` (`active`)
     3. `Irrational Numbers` (`active`, covers irrationality proofs of √2, √3, √5)
     4. `Euclid's Division Lemma (Optional Enrichment)` (`enrichment`)
2. **`SCI-10` Chapter 1 — `Chemical Reactions and Equations`:**
   - Existing ID (`3e4bd1ff-7dae-481c-b0bb-fc829fd0ea0c` in live DB) and all 4 concepts preserved untouched:
     1. `Chemical Equations` (`active`)
     2. `Balancing Chemical Equations` (`active`)
     3. `Types of Chemical Reactions` (`active`)
     4. `Oxidation and Reduction` (`active`)

---

## 3. New Chapters Added (`26` Total) & Existing Chapters Updated

- **Mathematics (`MATH-10`) — Chapters 2–14 Added (`13` new chapters, `14` total):**
  2. `Polynomials`
  3. `Pair of Linear Equations in Two Variables`
  4. `Quadratic Equations`
  5. `Arithmetic Progressions`
  6. `Coordinate Geometry`
  7. `Triangles`
  8. `Circles`
  9. `Introduction to Trigonometry`
  10. `Some Applications of Trigonometry`
  11. `Areas Related to Circles`
  12. `Surface Areas and Volumes`
  13. `Statistics`
  14. `Probability`

- **Science (`SCI-10`) — Chapters 2–14 Added (`13` new chapters, `14` total across 5 Units):**
  - **Unit I — Chemical Substances: Nature & Behaviour (`25 marks`):**
    - Ch 1: `Chemical Reactions and Equations` *(Existing chapter updated non-destructively only to append `"Unit I — Chemical Substances: Nature & Behaviour (25 marks)"` to `learning_objectives` if no Unit tag was present; title, glimpse, ID, and concepts preserved untouched.)*
    - Ch 2: `Acids, Bases & Salts`
    - Ch 3: `Metals & Non-metals`
    - Ch 4: `Carbon Compounds`
  - **Unit II — World of Living (`25 marks`):**
    - Ch 5: `Life Processes`
    - Ch 6: `Control & Coordination`
    - Ch 7: `Reproduction`
    - Ch 8: `Heredity & Evolution`
  - **Unit III — Natural Phenomenon (`12 marks`):**
    - Ch 9: `Light`
    - Ch 10: `Human Eye & Vision`
  - **Unit IV — Effects of Current (`13 marks`):**
    - Ch 11: `Electricity`
    - Ch 12: `Magnetic Effects of Current`
  - **Unit V — Natural Resources (`5 marks`):**
    - Ch 13: `Sources of Energy`
    - Ch 14: `Environment`

---

## 4. Subtopics Added (`92` New Ordered Concepts)

Structured subtopics (with `simple_explanation`, `detailed_explanation`, worked `examples`, `formulas_definitions`, `quick_revision_notes`, and sequential `order_index` `1..N`) were added in `apps/backend/app/services/cbse_class10_curriculum_data.py` and `supabase/seed/0004_cbse_class10_full_curriculum.sql`:
- **Mathematics Ch 2–14:** **45** subtopics (Ch 2: 3, Ch 3: 5, Ch 4: 4, Ch 5: 3, Ch 6: 2, Ch 7: 5, Ch 8: 3, Ch 9: 3, Ch 10: 2, Ch 11: 3, Ch 12: 4, Ch 13: 6, Ch 14: 2). Combined with Ch 1's 4 existing concepts = **49** total concepts.
- **Science Ch 2–14:** **47** subtopics (Ch 2: 4, Ch 3: 4, Ch 4: 7, Ch 5: 4, Ch 6: 3, Ch 7: 3, Ch 8: 2, Ch 9: 6, Ch 10: 2, Ch 11: 5, Ch 12: 3, Ch 13: 2, Ch 14: 2). Combined with Ch 1's 4 existing concepts = **51** total concepts.
- **Combined Expansion Total:** **26 chapters + 92 subtopics** (`100` total concepts across all 28 chapters).

---

## 5. Database & Backend Architecture Details

- **No Schema Migration Required:** Existing `classes`, `subjects`, `chapters`, and `concepts` tables represent the complete hierarchy without needing unapplied PostgreSQL columns (which avoids breaking live Supabase ORM queries while migrations remain unapplied).
- **Database-Driven Science Units & Weightage:** Each Science chapter stores its `"Unit <Roman> — <Name> (<Marks> marks)"` entry inside `learning_objectives` / `glimpse` in PostgreSQL. Pure Python `@property` accessors (`unit_number`, `unit_name`, `unit_marks`) on `Chapter` (`apps/backend/app/models/core.py`) populate `ChapterOut` (`apps/backend/app/schemas/academic.py`) and `StudentChapterProgressSummaryOut` (`apps/backend/app/services/academic_service.py`) dynamically without changing DB columns.
- **Idempotent Seeding Endpoints & SQL Script:**
  - Preserved `POST /api/v1/admin/syllabus/initialize-cbse-10/{class_id}` (`full=false` default for backward compatibility with Day 2 tests).
  - Added `POST /api/v1/admin/syllabus/expand-cbse-10/{class_id}` (`expand_cbse_class10_curriculum` in `apps/backend/app/services/syllabus_seed_service.py`).
  - Generated idempotent SQL seed `supabase/seed/0004_cbse_class10_full_curriculum.sql` matching `(subject_id, chapter_number)` and `(chapter_id, order_index)` with `ON CONFLICT DO NOTHING` (**not executed against live Supabase**).

---

## 6. Admin, Teacher & Student Application Integration

- **Admin Dashboard (`apps/admin/src/api/client.ts`, `apps/admin/src/pages/AcademicManagementPage.tsx`):**
  - Added `expandCbseClass10` client action and **"Expand Full 14-Chapter Curriculum"** button.
  - Chapters section displays total chapter count, groups Science chapters under database-driven `Unit <N>: <Unit Name> (<Marks> marks)` headers, renders concepts under each selected chapter, and preserves publish/draft toggles and archive/restore controls.
- **Teacher Mobile App (`apps/mobile/src/api/client.ts`, `apps/mobile/src/screens/teacher/TeacherAcademicScreen.tsx`):**
  - Displays assigned subject chapters grouped by Science Unit + marks headers (when present) and lists all ordered subtopics with taught-status toggles and material creation scoped to assigned subjects.
- **Student Mobile App (`apps/mobile/src/screens/student/StudentLearnScreen.tsx`, `ChapterOverviewScreen.tsx`):**
  - Displays all 14 Maths and 14 Science chapters in syllabus order (`chapter_number` 1..14), renders database-driven Science Unit headers and marks badges, displays subtopics in order inside each chapter, and preserves the 80% chapter mastery progression gate (Chapters 2–14 remain **locked** until prior chapters pass).

---

## 7. Duplicate, Idempotency & Validation Checks

Verified in `apps/backend/tests/test_phase19_curriculum_expansion.py`:
- Calling `expand-cbse-10/{class_id}` after `initialize-cbse-10/{class_id}` adds exactly `26` chapters and `92` concepts while preserving Ch 1 IDs, glimpses, and concept IDs.
- Calling `expand-cbse-10/{class_id}` a second time returns `subjects_created=0, chapters_created=0, concepts_created=0` with zero duplicate chapters or subtopics.
- Student `/student/academic` returns 14 Maths + 14 Science chapters with Chapter 1 unlocked, Chapters 2–14 **locked**, and direct `GET /student/chapters/{ch2_id}` returning HTTP `403`.
- Teacher `/teacher/academic` returns scoped subject chapters with verified unit numbers/marks and ordered subtopics.
- Subject archive/restore continues working cleanly.

---

## 8. Automated Verification Results (After Final Edits)

- **Backend Pytest Suite (`.\.venv\Scripts\pytest.exe -v` in `C:\Client\PERC\apps\backend`):**
  - **31 passed, 1 warning in 36.24s** (`StarletteDeprecationWarning`, exit code `0`, no live Gemini API calls).
- **Admin Production Build (`npx tsc -b && npm run build` in `C:\Client\PERC\apps\admin`):**
  - **Passed** (`1637 modules transformed`, `built in 16.39s`, exit code `0`).
- **Mobile TypeScript Check (`npm run typecheck` -> `tsc --noEmit` in `C:\Client\PERC\apps\mobile`):**
  - **Passed** (exit code `0`).
- **Mobile Expo Android Export (`$env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android` in `C:\Client\PERC\apps\mobile`):**
  - **Passed** (`Android Bundled 24388ms index.ts (2725 modules)`, `_expo/static/js/android/index-d82f041c2294a0a63b4cf3e75b7e8f1d.hbc` `5.78 MB`, exit code `0`).

---

## 9. Known Limitations

1. **Live Database Not Mutated:** Per Phase 19 stop rules, neither `supabase/seed/0004_cbse_class10_full_curriculum.sql` nor `POST /admin/syllabus/expand-cbse-10/{class_id}` has been executed against live Supabase yet; the live database still holds Chapter 1 Maths & Science until explicitly triggered/seeded.
2. **Question Bank Coverage for Chapters 2–14:** Phase 19 covers curriculum chapters and subtopics; `question_seed_service.py` / `seed/0003` still contains seeded questions only for Chapter 1. Questions for Chapters 2–14 can be added manually or via the Admin AI Question Generator.
3. **Custom Manually Created Chapters:** If an administrator creates a new unit manually, unit headers appear automatically when its `learning_objectives` or `glimpse` includes the `"Unit <Roman/Num> — <Name> (<Marks> marks)"` format.
