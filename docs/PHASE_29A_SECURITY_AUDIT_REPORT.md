# PERC — Phase 29A: Security Hardening & Database Access Audit

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICT READ-ONLY SECURITY AUDIT  
**Final Decision:** **PASS WITH LIMITATIONS — SPECIFIC SECURITY FIXES REQUIRED**

*Explicit Confirmation: No migration `0014`, no other migrations, no live Supabase data/policy/Storage writes, no Gemini calls, no secret exposure, and no git commits/pushes/deploys were performed.*

---

## 1. Security Architecture Overview

- **Backend Authentication (`apps/backend/app/core/security.py`):**
  - Supports Supabase asymmetric **RS256/ES256 via JWKS** (`{SUPABASE_URL}/auth/v1/.well-known/jwks.json`, `timeout=10`) with `PyJWKClient` caching (`maxsize=4`), plus HS256 strictly gated by `supabase_allow_hs256`.
  - Validates `alg`, signature, `audience`, `issuer` (`{SUPABASE_URL}/auth/v1`), expiration (`ExpiredSignatureError` → HTTP `401`), and handles `PyJWKClientConnectionError` (`503`) / `PyJWKClientError` (`401`) cleanly.
  - Resolves user identity from PostgreSQL `public.users` via `sub` UUID claim — **never trusts JWT role metadata**.
  - Rejects missing/malformed/expired tokens (`401`) and missing or `is_active = False` users (`403`).
- **Frontend Boundary:** Static test `test_phase18a_migration_0014_static.py` verifies Admin and Mobile frontends do **not** bypass FastAPI with direct PostgREST/Storage calls. All secrets (`DATABASE_URL`, `GEMINI_API_KEY`, service-role keys) remain backend-only.

---

## 2. Backend RBAC Audit (105 Route Handlers)

- **Static Guard Scan (`phase29a_rbac_scan.py`):** `TOTAL_ROUTES=105`, **`UNGUARDED_COUNT=0`** (every route under `apps/backend/app/api/v1/` enforces `admin_guard`, `teacher_guard`, `student_guard`, `parent_guard`, or `get_current_user`; public `/health` lives outside the guarded router modules).
- **Service-Level Ownership & Isolation Verified (automated `pytest`):**
  - Admin-only AI Question Generator, curriculum sync, archive/restore (`403` for teacher/student/parent).
  - Teacher assigned `(student_id, subject_id)` scoping across students, doubts, grading queue (`test_id=None` + weekly tests), and subjective evaluation (`403` on unassigned).
  - Student enrollment/ownership checks across chapters, locked progression gate, practice, tests, attempts, doubts, AI doubt sessions (`403` cross-student).
  - Parent linked-child scoping across overview, progress, attendance, and reports (`403` on unrelated student).

---

## 3. Live Supabase RLS Audit (Read-Only Metadata — `ldxswkcqmxomyifqnwyl`)

| Check | Live Result | Status |
|---|---|---|
| `public` tables | **35** | Matches ORM schema |
| `tables_without_rls` | **`[]` (0)** | **35 / 35 RLS enabled** |
| Active `public` policies | **68** | Active |
| Migration `0014` | **Not applied** | Intentionally left unapplied per user instruction |

**Known Direct-PostgREST Hardening Gaps (staged in unapplied `0014`):**
- Existing RLS helpers do not yet enforce `u.is_active = TRUE` / `s.is_active = TRUE` inside SQL helpers.
- Direct PostgREST `INSERT` on `test_attempts` / `ai_doubt_messages` relies on application routing rather than strict column-level `WITH CHECK` policies.
- `notifications` allows recipient `UPDATE` without trigger column immutability guard.
- Inherited `0006` `ALTER DEFAULT PRIVILEGES` grants on `0011`–`0013` tables should be revoked via `0014`.

*(Because frontends route exclusively through FastAPI, these gaps are **MEDIUM** defense-in-depth risks rather than active FastAPI bypasses — unless a user extracts a Supabase anon/user JWT and calls PostgREST directly.)*

---

## 4. Storage Policy Audit (`storage.buckets` & `storage.objects`)

Live read-only inspection confirmed:
- **Bucket:** `learning-materials`, **`public: false`** (private).
- **`SELECT` (`Scoped users can read authorized learning materials`):** **Properly scoped** via `is_admin()`, `is_teacher_assigned_to_subject()`, `is_student_enrolled_in_subject()`, `is_parent_linked_to_subject()`, plus `lm.is_published = true`, `c.is_published = true`, `c.is_active = true`.
- **`INSERT` (`Admins and Teachers can upload learning materials`):** **Gap (MEDIUM)** — allows any `'teacher'` role to insert into `learning-materials` without checking `split_part(name, '/', 1) = c.id::text` + `c.is_active = TRUE` + `is_teacher_assigned_to_subject(c.subject_id)`.
- **`UPDATE` (`Admins and Teachers can update learning materials`):** **Gap (MEDIUM)** — missing explicit `WITH CHECK` clause and teacher chapter-ownership prefix check.

Both `INSERT` and `UPDATE` gaps are already corrected inside unapplied migration `0014`.

---

## 5. Migration `0014` Statement-by-Statement Review (Unapplied)

Reviewed `supabase/migrations/0014_security_and_rls_hardening.sql` (488 lines, verified by static SQL assertions in `test_phase18a_migration_0014_static.py`):

| Section | Objective | Vulnerability Addressed | App Compatibility | Rollback / Testing Needed |
|---|---|---|---|---|
| **§1** RLS helper functions (`is_student_owner`, `is_teacher_of_student`, `is_parent_of_student`, `is_teacher_assigned_to_subject`, `is_student_enrolled_in_subject`, `is_parent_linked_to_subject`, `is_teacher_of_student_subject`) | Require `u.is_active = TRUE` & `s.is_active = TRUE` | Deactivated users / archived subjects retaining direct PostgREST access | Full (FastAPI already checks `is_active`) | Re-create prior functions; live 4-role PostgREST test recommended |
| **§2** `test_attempts_student_insert` | Enforce `status='in_progress'`, zero scores, null mastery fields | Forged direct PostgREST `evaluated` / `chapter_passed` attempt inserts | Full (FastAPI creates attempts server-side) | Drop/recreate prior policy |
| **§3** `ai_messages_student_read` | Drop student write policy; `SELECT` only | Forged assistant messages or `token_usage` manipulation | Full (FastAPI writes AI messages) | Re-add prior policy |
| **§4** `topic_doubts` & `topic_doubt_messages` + `guard_topic_doubts_student_update()` | Subject-scoped teacher access; active/published concept check; block student field tampering | Cross-subject teacher reads/writes; forged doubt answers/status | Full (`NULL` `concept_id` check noted from Phase 18C) | Drop/recreate policies & trigger |
| **§5** `concept_teaching_progress`, `test_attempt_questions`, `learning_materials`, `notifications` + `guard_notifications_recipient_update()` | Drop wide-open `teaching_progress_read_auth`; restrict notification updates to `is_read` | Cross-class reads; recipient tampering with notification content/ownership | Full (trusted backend unaffected when `auth.uid() IS NULL`) | Drop/recreate policies & trigger |
| **§6** Storage `INSERT`/`UPDATE` + `idx_learning_materials_storage_path` | Scope teachers to active assigned `{chapter_id}/...` paths; add `WITH CHECK` | Cross-chapter/cross-subject teacher uploads/overwrites | Full (FastAPI uploads under `{chapter_id}/...`) | Drop/recreate Storage policies |
| **§7** `REVOKE` / `GRANT` + `ALTER DEFAULT PRIVILEGES` | Revoke `TRUNCATE`/`TRIGGER`/`REFERENCES`, `PUBLIC`/`anon` writes, reset `0006` defaults | Over-permissive default grants on `0011`–`0013` and future tables | Full (FastAPI backend DB role unaffected) | Re-grant if needed |

**Status:** **Migration `0014` remains UNAPPLIED** as instructed.

---

## 6. Historical Data Integrity Reconciliation (Zero PII)

Read-only live counts on `ldxswkcqmxomyifqnwyl`:

| Table | Phase 23A Preflight | Phase 23C Pre/Post | Phase 28 | **Phase 29A Live** | Explanation |
|---|---:|---:|---:|---:|---|
| `test_attempts` | 16 | 22 | 22 | **22** | `19` `practice` (`evaluated`), `2` `weekly_test` (`evaluated`), `1` `chapter_mastery` (`pending_review`). By day: `2026-12-16`: `7`, `2026-12-17`: `8`, `2026-12-22`: `7` — normal dev testing between Phase 23A and Phase 23C. Zero unexpected changes since 23C. |
| `test_attempt_questions` | — | 14 | 14 | **14** | Unchanged since Phase 23C |
| `student_answers` | — | 38 | 38 | **38** | Unchanged since Phase 23C |
| `student_chapter_mastery` | — | 5 | 5 | **5** | Unchanged since Phase 23C |
| `student_question_exposure` | — | 11 | 11 | **11** | Unchanged since Phase 23C |
| `notifications` | — | 11 | 6 | **6** | All `6` remaining rows are `is_read = false`; `5` previously-read notifications were pruned by the existing 3-hour expiry helper during normal runtime. |

---

## 7. Vulnerabilities, Severity & Production Blockers

| Severity | Finding | Status | Recommended Action |
|---|---|---|---|
| **MEDIUM** | Live Storage `INSERT`/`UPDATE` policies do not scope teachers to `{chapter_id}/...` or include explicit `WITH CHECK` | Open on live DB | Apply reviewed migration `0014` when approved |
| **MEDIUM** | Direct PostgREST hardening gaps (`is_active` in SQL helpers, forged `test_attempts`/`ai_doubt_messages` inserts, `notifications` column trigger, `0006` default privileges) | Open on live DB | Apply reviewed migration `0014` when approved |
| **MEDIUM** | No live multi-role authenticated PostgREST/Storage penetration test executed | Deferred | Run after `0014` is applied in a staging window |
| **MEDIUM** | Production HTTPS hosting, CORS tightening, and scheduled cron for 3-hour expiry | Deferred | Configure before production launch |
| **LOW** | Pre-existing duplicate prompt in `MATH-10` Ch 1.3 (`0` refs) | Open | Optional soft-archive or prompt reword |
| **INFO** | FastAPI RBAC (`105/105` routes guarded), JWT/JWKS validation, and frontend isolation | **Healthy** | No action required |

---

## 8. Automated Verification Results

| Check | Result |
|---|---|
| Backend `pytest` suite (Phases 1–28, incl. RBAC, inactive users, `0014` static SQL validation, mastery, doubts, adaptive revision) | **41 passed, 0 failed** (`51.66s`, 5 benign warnings) |
| Static FastAPI RBAC route scan | **`105/105` guarded (`0` unguarded)** |
| Admin `tsc -b && vite build` | **Passed** (`1638 modules`, `508.81 kB`, `17.06s`) |
| Mobile `npm run typecheck` | **Passed** (`0` errors) |
| Expo Android export (`dist`) | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, `19.2s`) |
| Live Supabase read-only metadata audit | **Passed** (`35/35` RLS, `68` policies, private bucket) |

---

## 9. Final Decision

**PASS WITH LIMITATIONS — SPECIFIC SECURITY FIXES REQUIRED**

*FastAPI authentication, RBAC (`105/105` guarded), backend ownership checks, and historical data integrity are solid. Production readiness requires separate approval and application of migration `0014` (plus live multi-role PostgREST/Storage RLS testing and HTTPS/cron deployment configuration). No live database changes occurred during Phase 29A.*
