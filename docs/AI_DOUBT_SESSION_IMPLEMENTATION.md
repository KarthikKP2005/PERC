# PERC — AI Doubt Session Implementation Guide (Gemini API Integration)

**Implementation Date:** 2026-12-17  
**Feature:** PERC AI Doubt Session (CBSE Class 10 Mathematics & Science AI Tutor)  
**Target Stack:** FastAPI + `google-genai`, Supabase PostgreSQL (RLS), Expo React Native + NativeWind, React + Vite Admin Dashboard

---

## 1. Architecture Overview

PERC AI Doubt Session complements the existing Teacher **Topic Doubt Clearance** workflow (`public.topic_doubts`) without altering it:

1. **Isolated Provider Layer ([apps/backend/app/services/gemini_service.py](file:///c:/Client/PERC/apps/backend/app/services/gemini_service.py)):**
   - Wraps the official Google Gen AI SDK (`google-genai>=1.0.0`, `GoogleGenAIDoubtProvider`) behind the `AIDoubtProvider` protocol.
   - Builds a CBSE Class 10 patient-tutor system prompt grounded in approved PERC `Chapter`, `Concept`, and published text `LearningMaterial` content.
   - Enforces request timeouts via `types.HttpOptions(timeout=timeout_ms)` and normalizes quota exhaustion (`429`), model unavailability (`503`), timeouts (`504`), and upstream transport errors (`502`) into `GeminiProviderError` without logging API keys or sensitive student text.
2. **Domain & Rate-Limited Service Layer ([apps/backend/app/services/ai_doubt_service.py](file:///c:/Client/PERC/apps/backend/app/services/ai_doubt_service.py)):**
   - Restricts access initially to authenticated **CBSE Class 10 students** enrolled in **Mathematics (`MATH-10`)** or **Science (`SCI-10`)** (verifying `StudentProfile`, `SchoolClass`, `StudentSubjectMapping`, and published `Chapter`/`Concept`).
   - Enforces strict session ownership (`session.student_id == student.id`), bounded message length (`AI_DOUBT_MAX_MESSAGE_LENGTH`), bounded context history (`AI_DOUBT_MAX_CONTEXT_MESSAGES`), and per-student rolling hourly rate limits (`AI_DOUBT_RATE_LIMIT_PER_HOUR`).
   - Persists sanitized provider failure telemetry (`status='error'`, `error_category`) in `ai_doubt_messages` for Admin oversight while returning actionable HTTP error codes (`429`, `503`, `504`, `502`) to the client.
   - Supports one-tap **Teacher Escalation** (`Still confused? Ask your teacher`), creating a standard `TopicDoubt` record and triggering assigned teacher notifications.
3. **Student Mobile Interface ([AIDoubtSessionScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/AIDoubtSessionScreen.tsx)):**
   - Accessible from Student Home ([StudentHomeScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/StudentHomeScreen.tsx)), Chapter Overview ([ChapterOverviewScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/ChapterOverviewScreen.tsx)), and Concept Study ([ConceptDetailScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/ConceptDetailScreen.tsx)) via [HomeStackNavigator.tsx](file:///c:/Client/PERC/apps/mobile/src/navigation/HomeStackNavigator.tsx).
   - Provides session history bar, `+ New Chat` subject/chapter selector, `Delete` session, Student/AI message bubbles, `"PERC AI Tutor is thinking..."` typing indicator, contextual suggested prompts, quick learning mode chips (*Simpler explanation*, *Step-by-step*, *Hint only*, *Follow-up quiz*), retry handling on errors, and teacher escalation UI.
4. **Admin Usage Oversight ([PerformancePage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/PerformancePage.tsx)):**
   - Displays aggregate metrics: total sessions, total student/AI messages, API errors & quota failures, prompt/output/total tokens, approximate reference USD cost estimate, and usage by subject and chapter—without exposing private student chat transcripts.

---

## 2. Database Schema & RLS ([0008_ai_doubt_sessions.sql](file:///c:/Client/PERC/supabase/migrations/0008_ai_doubt_sessions.sql))

Applied cleanly to live Supabase PostgreSQL (`ROW LEVEL SECURITY` enabled on both tables):

### `public.ai_doubt_sessions`
- `id UUID PRIMARY KEY`
- `student_id UUID NOT NULL REFERENCES public.student_profiles(id) ON DELETE CASCADE`
- `title TEXT NOT NULL`
- `subject_id UUID NOT NULL REFERENCES public.subjects(id) ON DELETE CASCADE`
- `chapter_id UUID REFERENCES public.chapters(id) ON DELETE SET NULL`
- `concept_id UUID REFERENCES public.concepts(id) ON DELETE SET NULL`
- `created_at`, `updated_at` (`trg_ai_doubt_sessions_updated_at`)

### `public.ai_doubt_messages`
- `id UUID PRIMARY KEY`
- `session_id UUID NOT NULL REFERENCES public.ai_doubt_sessions(id) ON DELETE CASCADE`
- `role TEXT NOT NULL CHECK (role IN ('student', 'assistant', 'system'))`
- `message TEXT NOT NULL`
- `model TEXT`
- `token_usage JSONB NOT NULL DEFAULT '{}'::jsonb`
- `status TEXT NOT NULL DEFAULT 'ok' CHECK (status IN ('ok', 'error'))`
- `error_category TEXT`
- `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`

### Indexes & Policies
- Indexes: `idx_ai_sessions_student_updated`, `idx_ai_sessions_subject_chapter`, `idx_ai_messages_session_created`, `idx_ai_messages_status`.
- RLS Policies:
  - `ai_sessions_student_own`: Student reads/writes only own sessions for enrolled subjects.
  - `ai_sessions_admin_select`: Admin read-only oversight.
  - `ai_messages_student_own`: Student reads/writes only messages inside own sessions.
  - `ai_messages_admin_select`: Admin read-only oversight.
- No API keys or provider credentials are stored in the database.

---

## 3. Environment Configuration

Backend-only variables ([apps/backend/app/core/config.py](file:///c:/Client/PERC/apps/backend/app/core/config.py), [apps/backend/.env.example](file:///c:/Client/PERC/apps/backend/.env.example), [.env.example](file:///c:/Client/PERC/.env.example)):

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | `""` | Backend-only Gemini Developer API key (never exposed to Mobile, Admin, or Git) |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Configurable Gemini model ID |
| `GEMINI_TIMEOUT_SECONDS` | `25` | HTTP timeout passed to `google-genai` `HttpOptions` (ms) |
| `AI_DOUBT_RATE_LIMIT_PER_HOUR` | `20` | Rolling hourly student message cap |
| `AI_DOUBT_MAX_CONTEXT_MESSAGES` | `12` | Max prior conversation turns sent to Gemini |
| `AI_DOUBT_MAX_MESSAGE_LENGTH` | `1500` | Max student message length (characters) |

---

## 4. Authenticated Backend Endpoints ([ai_doubt.py](file:///c:/Client/PERC/apps/backend/app/api/v1/ai_doubt.py))

| Method & Path | Role Guard | Behavior |
| :--- | :--- | :--- |
| `POST /api/v1/student/ai-doubt/sessions` | `student` | Creates contextual Class 10 Math/Science session (`201`) |
| `GET /api/v1/student/ai-doubt/sessions` | `student` | Lists current student's sessions (`200`) |
| `GET /api/v1/student/ai-doubt/sessions/{session_id}` | `student` | Returns session messages & suggested prompts (owner-only; `403` cross-student) |
| `POST /api/v1/student/ai-doubt/sessions/{session_id}/messages` | `student` | Validates size/rate limit, calls grounded Gemini provider, stores student & AI turns (`200`) |
| `DELETE /api/v1/student/ai-doubt/sessions/{session_id}` | `student` | Deletes owned session and cascades messages (`204`) |
| `POST /api/v1/student/ai-doubt/sessions/{session_id}/escalate` | `student` | Transfers doubt into existing `topic_doubts` teacher workflow (`201`) |
| `GET /api/v1/admin/ai-doubt/analytics` | `admin` | Returns aggregate session/message/error/token/cost telemetry (`200`) |

---

## 5. Security Verification & Automated Testing

All automated backend tests use a mocked `AIDoubtProvider` (`get_doubt_provider_dep` override) and never consume real Gemini API quota.

### Executed Verification Summary
- **Backend Pytest Suite ([test_ai_doubt_session.py](file:///c:/Client/PERC/apps/backend/tests/test_ai_doubt_session.py) + existing Day 1–9 suites):** `16 passed, 1 warning in 13.75s` covering:
  - Unauthenticated (`401`) & non-student role denial (`403`),
  - Class 10 + Math/Science enrollment gating (`403` for unenrolled Science, non-Math/Science History, and Class 9),
  - Empty & oversized message validation (`400`),
  - Grounded CBSE Class 10 prompt construction & bounded history turns,
  - Cross-student access denial (`403` on detail, send, escalate, delete),
  - Mocked provider timeout (`504`) and quota exhaustion (`429`) error telemetry recording,
  - Per-student hourly rate limiting (`429`),
  - Teacher escalation into `topic_doubts` (`201`) + Teacher answer (`200`),
  - Admin aggregate analytics (`200`, `403` for students) with zero chat text exposure,
  - Owner session deletion (`204`).
- **Admin Web Build (`apps/admin`):** `tsc -b && vite build` passed (`1637` modules, `15.67s`).
- **Mobile TypeScript (`apps/mobile`):** `npm run typecheck` passed (`exit 0`).
- **Android Expo Bundle Export (`apps/mobile`):** `npx expo export --platform android` passed (`2724` modules, `116311ms`, `.hbc` `5.74 MB`, `17` assets).
- **Live Supabase RLS Probe:** Verified `ai_doubt_sessions` RLS blocks anonymous access (`401`) and returns `[]` for non-student authenticated teacher accounts (`200`).
- **Secret Hygiene Scan:** Confirmed zero occurrences of `GEMINI_API_KEY` in `apps/admin/src`, `apps/mobile/src`, or `git ls-files "*env*"`.

---

## 6. Changed Files & Migrations

- **Database Migration:** [supabase/migrations/0008_ai_doubt_sessions.sql](file:///c:/Client/PERC/supabase/migrations/0008_ai_doubt_sessions.sql) (applied live)
- **Backend:**
  - [apps/backend/requirements.txt](file:///c:/Client/PERC/apps/backend/requirements.txt)
  - [.env.example](file:///c:/Client/PERC/.env.example), [apps/backend/.env.example](file:///c:/Client/PERC/apps/backend/.env.example)
  - [apps/backend/app/core/config.py](file:///c:/Client/PERC/apps/backend/app/core/config.py)
  - [apps/backend/app/models/core.py](file:///c:/Client/PERC/apps/backend/app/models/core.py), [apps/backend/app/models/__init__.py](file:///c:/Client/PERC/apps/backend/app/models/__init__.py)
  - [apps/backend/app/schemas/ai_doubt.py](file:///c:/Client/PERC/apps/backend/app/schemas/ai_doubt.py)
  - [apps/backend/app/services/gemini_service.py](file:///c:/Client/PERC/apps/backend/app/services/gemini_service.py)
  - [apps/backend/app/services/ai_doubt_service.py](file:///c:/Client/PERC/apps/backend/app/services/ai_doubt_service.py)
  - [apps/backend/app/api/v1/ai_doubt.py](file:///c:/Client/PERC/apps/backend/app/api/v1/ai_doubt.py), [apps/backend/app/api/v1/router.py](file:///c:/Client/PERC/apps/backend/app/api/v1/router.py)
  - [apps/backend/tests/test_ai_doubt_session.py](file:///c:/Client/PERC/apps/backend/tests/test_ai_doubt_session.py)
- **Mobile (`apps/mobile`):**
  - [apps/mobile/src/api/client.ts](file:///c:/Client/PERC/apps/mobile/src/api/client.ts)
  - [apps/mobile/src/navigation/HomeStackNavigator.tsx](file:///c:/Client/PERC/apps/mobile/src/navigation/HomeStackNavigator.tsx), [apps/mobile/src/navigation/RootNavigator.tsx](file:///c:/Client/PERC/apps/mobile/src/navigation/RootNavigator.tsx)
  - [apps/mobile/src/screens/student/AIDoubtSessionScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/AIDoubtSessionScreen.tsx)
  - [apps/mobile/src/screens/student/StudentHomeScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/StudentHomeScreen.tsx), [apps/mobile/src/screens/student/ChapterOverviewScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/ChapterOverviewScreen.tsx), [apps/mobile/src/screens/student/ConceptDetailScreen.tsx](file:///c:/Client/PERC/apps/mobile/src/screens/student/ConceptDetailScreen.tsx)
- **Admin Web (`apps/admin`):**
  - [apps/admin/src/api/client.ts](file:///c:/Client/PERC/apps/admin/src/api/client.ts)
  - [apps/admin/src/pages/PerformancePage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/PerformancePage.tsx)

---

## 7. Remaining Limitations

1. **Optional Usage Scope & Model Notes:** Scope is intentionally limited to enrolled CBSE Class 10 Mathematics & Science (`_verify_class10_math_science_access`). `GEMINI_API_KEY` is configured in `apps/backend/.env` with `GEMINI_MODEL=gemini-3.1-flash-lite` (updated after live API testing showed `gemini-2.5-flash` unavailable for new keys).
3. **Approximate Token Cost:** `estimated_cost_usd` uses static public Flash reference rates (`$0.15/1M` input, `$0.60/1M` output) and should be adjusted if `GEMINI_MODEL` changes to a Pro or updated tier.
