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
- Structured concept content (`simple_explanation`, `detailed_explanation`, step-by-step `examples`, typed `formulas_definitions`, `quick_revision_notes`), private Storage signed URLs, teacher PDF upload, and mobile `LearnStackNavigator`.

### Day 4 – Practice and Assessments
- Seeded 18 CBSE Class 10 questions (MCQ, numerical with tolerance, subjective) across `easy`/`medium`/`hard`, built Practice Arena + Weekly Timed Assessments (`assessment_service.py`), zero answer leakage before submission, and Mobile/Admin assessment UIs.

### Day 5 – Performance Analytics Engine
- Multi-factor Pandas/NumPy `RuleBasedMasteryCalculator`, `RuleBasedQuestionRecommender`, `intelligence/interfaces.py`, decoupled chapter progress, Student `ProgressStackNavigator`, and Admin `PerformancePage`.

### Day 6 – Teacher & Parent Integration, Automation & Analytics Hardening
- **Analytics Edge Cases & Trends**: Refined consistency calculation so upward improvement is not penalized; added chronological `attempt_trend` series to `StudentProgressOut`; verified zero attempts, 0% accuracy, pending subjective exclusion, sudden improvement vs decline, single-question fallback, and mastery upgrade auto-closing revisions.
- **Automation & Notification Engine (`automation/`)**:
  - `NotificationDispatcher` (`in_app`, `fcm` adapter, `whatsapp_sim` adapter).
  - Automated `evaluate_teacher_interventions_for_student`, `generate_weekly_report_for_student`, and `run_exam_reminders_job`.
- **Teacher, Parent & Admin APIs (`engagement_service.py`, `engagement.py`)**:
  - Teacher attempt inspection & subjective grading UI, attendance logging, parent-visible feedback, and auditable intervention review (`approved_at` + logged `TeacherFeedback` + notifications).
  - Strictly child-scoped Parent APIs (`/parent/children/{student_id}/progress`, `/attendance`, `/reports`) enforcing `student_parent_mapping` (`403` for unlinked parents).
  - Admin Academic Calendar, weekly report generation, and exam reminder trigger.
- **Frontend Completion**: Built Admin `ReportsPage.tsx`, Mobile `TeacherStudentsStackNavigator.tsx` (`TeacherStudentDetailScreen.tsx`), `TeacherAttendanceScreen.tsx`, subjective grading in `TeacherAssessmentsHubScreen.tsx`, and Parent `ParentProgressScreen.tsx`, `ParentAttendanceScreen.tsx`, and `ParentReportsScreen.tsx`.

---

## 2. Pending Tasks & Mandatory Milestone

### Mandatory Live Supabase Verification Gate (Before Final Integration Day)
| Area | Verification Scope |
| :--- | :--- |
| **RLS Security** | Execute actual PostgreSQL policies using separate `admin`, `teacher`, `student`, and `parent` accounts. |
| **User Provisioning** | Verify every student/teacher record maps cleanly to a real Supabase Auth `auth.users(id)` user. |
| **Academic Allocations** | Confirm students cannot access unenrolled subjects, draft chapters, or unauthorized records. |
| **Learning Materials** | Verify private `learning-materials` Supabase Storage access is restricted to authorized users and signed URLs resolve cleanly. |

### Remaining Build Schedule (Day 7)
- **Day 7 – Integration, Verification & APK**: Live Supabase verification gate, full 15-step acceptance test across 4 live accounts, responsive Android check, Settings/Platform config polish, and Android APK build.

---

## 3. Verified Test & Build Results (Observed)

| Component | Command | Result | Scope & Notes |
| :--- | :--- | :--- | :--- |
| Backend Tests | `.\.venv\Scripts\pytest.exe -v` | **14 passed** (`13.20s`) | `test_day1` (3) + `test_day2` (2) + `test_day3` (2) + `test_day4` (2) + `test_day5` (3) + `test_day6_integration.py` (2, including full 4-role end-to-end journey & unlinked parent `403` isolation) |
| Admin Web | `npm run build` (`tsc -b && vite build`) | **Passed** (`15.61s`) | 1637 modules transformed, `dist/` built cleanly |
| Mobile App | `npm run typecheck` & `npx expo export --platform android` | **Passed** | Zero TS errors; Android Metro bundled 2721 modules (`5.7 MB` `.hbc`) |

---

## 4. Known Limitations
1. **Live Supabase Execution**: Migrations (`0001`–`0004`), SQL seeds (`0001`–`0002`), PostgreSQL RLS, and Storage signed URLs remain unverified against a live Supabase instance until `.env` credentials are configured.
2. **Supabase Auth User Provisioning**: Admin-created users currently create `public.users` rows (optionally accepting `auth_user_id`); automated `auth.users` provisioning via `SUPABASE_SERVICE_ROLE_KEY` is pending live Supabase setup.
3. **Admin Example/Formula JSON Editor**: Admins can edit `simple_explanation`, `detailed_explanation`, `quick_revision_notes`, and `syllabus_status` in the UI; an interactive row editor for `examples` and `formulas_definitions` arrays can be added alongside Day 4's Question Bank UI.
