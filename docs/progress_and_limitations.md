# PERC — Progress Log, Test Results & Known Limitations

## 1. Completed Tasks

### Day 1 – Foundation
- Initialized Git repository and monorepo structure (`apps/backend`, `apps/admin`, `apps/mobile`, `supabase/migrations`, `supabase/seed`, `docs`).
- Created PostgreSQL schema (`0001_initial_schema.sql`), RLS policies (`0002_rls_policies.sql`), and private Storage bucket (`0003_storage_buckets.sql`) covering 28 normalized tables.
- Implemented FastAPI core, Supabase JWT verification, RBAC role guards, `/api/v1/health`, `/api/v1/auth/me`, and role-scoped `/overview` endpoints.
- Built React + Vite + Tailwind Admin web shell and Expo + NativeWind Mobile shell (`StudentTabs`, `TeacherTabs`, `ParentTabs`) with form-validated auth and loading/empty/error states.

### Day 2 – Security Hardening & Academic Management
- Hardened JWT verification (`HS256` + `RS256`/`ES256` JWKS + `aud` check), added `0004_rls_hardening.sql`, and scoped teacher overview exams to assigned subjects.
- Implemented Admin CRUD APIs & UI for classes, subjects, chapters, concepts, learning materials, students (with parent link + status toggle), teachers, teacher-student allocations, and student-subject mappings.
- Seeded CBSE Class 10 **Mathematics: Real Numbers** (*Euclid's Division Lemma* tagged `enrichment`) and **Science: Chemical Reactions and Equations**.

### Day 3 – Learning Module
- **Structured Concept Content Model**: Enriched every concept in *Real Numbers* and *Chemical Reactions and Equations* with `simple_explanation`, `detailed_explanation`, step-by-step `examples` (`title`, `problem`, `steps`, `solution`, `concept_tag`), typed `formulas_definitions` (`kind`, `label`, `expression`, `notes`), and bulleted `quick_revision_notes` (`syllabus_seed_service.py` & `0002_cbse_class10_syllabus.sql`).
- **Student Learning & Private Material APIs**:
  - Added `GET /api/v1/student/chapters/{chapter_id}`, `GET /api/v1/student/concepts/{concept_id}` (with `previous_concept_id` / `next_concept_id` navigation), and `GET /api/v1/student/materials/{material_id}/access` in `student_academic.py`.
  - Added `storage_service.py` for short-lived Supabase Storage signed URLs and `POST /api/v1/teacher/materials/upload` (multipart file upload restricted by subject assignment, allowed extension, and 10 MB limit).
- **Admin & Mobile Student UI**:
  - Upgraded `AcademicManagementPage.tsx` so Admins can edit `detailed_explanation`, `quick_revision_notes`, and material publish status without code changes.
  - Built `LearnStackNavigator.tsx`, `StudentLearnScreen.tsx`, `ChapterOverviewScreen.tsx` (glimpse, learning objectives, concept roadmap, materials/PDFs), and `ConceptDetailScreen.tsx` (Learn / Examples / Formulas / Revision tabs + Previous/Next navigation).

---

## 2. Pending Tasks & Mandatory Milestone

### Mandatory Live Supabase Verification Gate (Before Final Integration Day)
| Area | Verification Scope |
| :--- | :--- |
| **RLS Security** | Execute actual PostgreSQL policies using separate `admin`, `teacher`, `student`, and `parent` accounts. |
| **User Provisioning** | Verify every student/teacher record maps cleanly to a real Supabase Auth `auth.users(id)` user. |
| **Academic Allocations** | Confirm students cannot access unenrolled subjects, draft chapters, or unauthorized records. |
| **Learning Materials** | Verify private `learning-materials` Supabase Storage access is restricted to authorized users and signed URLs resolve cleanly. |

### Remaining Build Schedule (Days 4–7)
- **Day 4 – Practice & Assessments**: Question bank CRUD, MCQ/numerical/subjective practice arena, timed weekly tests, server-side auto-evaluation, `test_attempts`/`student_answers` persistence.
- **Day 5 – Performance Analytics Engine**: Pandas/NumPy mastery calculator, `MIN_ATTEMPTS_FOR_CLASSIFICATION` guard, weak-concept detection, non-repeating targeted recommendations, progress charts.
- **Day 6 – Teacher & Parent Integration + Automation**: Attendance recording, subjective grading, teacher intervention approval, parent weekly reports (in-app + WhatsApp simulation), FCM reminders.
- **Day 7 – Integration, Verification & APK**: Live Supabase verification gate, full 15-step acceptance test across 4 live accounts, responsive Android check, and Android APK build.

---

## 3. Verified Test & Build Results (Observed)

| Component | Command | Result | Scope & Notes |
| :--- | :--- | :--- | :--- |
| Backend Tests | `.\.venv\Scripts\pytest.exe -v` | **7 passed** (`4.21s`) | `test_day1_foundation.py` (3) + `test_day2_academic.py` (2) + `test_day3_learning.py` (2) on in-memory SQLite + test JWTs |
| Admin Web | `npm run build` (`tsc -b && vite build`) | **Passed** (`14.56s`) | 1635 modules transformed, `dist/` built cleanly |
| Mobile App | `npm run typecheck` & `npx expo export --platform android` | **Passed** | Zero TS errors; Android Metro bundled 2707 modules (`5.6 MB` `.hbc`) |

---

## 4. Known Limitations
1. **Live Supabase Execution**: Migrations (`0001`–`0004`), SQL seeds (`0001`–`0002`), PostgreSQL RLS, and Storage signed URLs remain unverified against a live Supabase instance until `.env` credentials are configured.
2. **Supabase Auth User Provisioning**: Admin-created users currently create `public.users` rows (optionally accepting `auth_user_id`); automated `auth.users` provisioning via `SUPABASE_SERVICE_ROLE_KEY` is pending live Supabase setup.
3. **Admin Example/Formula JSON Editor**: Admins can edit `simple_explanation`, `detailed_explanation`, `quick_revision_notes`, and `syllabus_status` in the UI; an interactive row editor for `examples` and `formulas_definitions` arrays can be added alongside Day 4's Question Bank UI.
