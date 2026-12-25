# PERC — Phase 23A: Staging Readiness & Synchronization Preflight Report

**Preflight Date:** 2026-12-22  
**Mode:** STRICT READ-ONLY PREFLIGHT (zero database writes, zero migrations applied, zero seeds executed, zero Gemini calls)

---

## 1. Executive Summary

A read-only preflight inspection was executed against the configured repository and Supabase PostgreSQL instance (`ldxswkcqmxomyifqnwyl.supabase.co`). All 35 public tables have RLS enabled (`68` active policies), the curriculum/question seeders are idempotent and non-destructive to student/assessment history, and **400** progressive questions + **100** CBSE Class 10 concepts are ready in source.

**Final Readiness Decision:** **`READY WITH REQUIRED PRECONDITIONS`**

---

## 2. Confirmed Staging Environment Identity

- **`APP_ENV` (`apps/backend/.env`):** `development` (not explicitly labeled `staging`).
- **Supabase Project Host:** `ldxswkcqmxomyifqnwyl.supabase.co` (`aws-1-ap-northeast-1.pooler.supabase.com:5432`, database `postgres`).
- **Current Live Record Counts (Read-Only `SET TRANSACTION READ ONLY`):**
  - `classes`: `1` | `subjects`: `4` | `chapters`: `4` | `concepts`: `9`
  - `questions`: `33` | `question_options`: `108`
  - `tests`: `2` | `test_attempts`: `16`
  - `student_profiles`: `2` | `teacher_profiles`: `2`
- **Identity Finding:** This is the same Supabase project previously used for Day 7–8 development/verification, containing existing test records (`16` attempts, `33` questions). Confirm explicitly that `ldxswkcqmxomyifqnwyl` is the intended staging target before executing Phase 23B.

---

## 3. Current Migration State

- **Repository Migrations:** `0001` through `0014` (`14` files in `supabase/migrations/`).
- **`supabase_migrations.schema_migrations`:** Records `['0001', '0002', '0003', '0004']`.
- **Actual Schema State:** `35` public tables exist with RLS enabled (`35/35`) and `68` active policies, indicating migrations `0005–0013` were applied via Supabase SQL Editor outside CLI migration tracking.
- **Migration 0014 (`0014_security_and_rls_hardening.sql`):** Intentionally unapplied per Phase 18C.

---

## 4. Curriculum Synchronization Analysis

Endpoint: `POST /api/v1/admin/syllabus/expand-cbse-10/{class_id}?refresh_content=true` (`syllabus_seed_service.py`)

- **Coverage:** `14` Mathematics chapters (`49` concepts) + `14` Science chapters (`51` concepts) = `100` concepts, including all 4 Phase 20B accuracy fixes (`MATH-10` 13.1, `SCI-10` 2.3, `SCI-10` 8.2, `SCI-10` 12.1).
- **ID & Order Preservation:** Matches existing `Subject` by `(class_id, code)`, `Chapter` by `(subject_id, chapter_number)`, and `Concept` by `(chapter_id, order_index)` (fallback `lower(title)`). Existing `Chapter.id`, `Concept.id`, `order_index`, `title`, and `syllabus_status` are **preserved**.
- **Fields Updated When `refresh_content=true`:** Only `simple_explanation`, `detailed_explanation`, `examples`, `formulas_definitions`, and `quick_revision_notes` on matching concepts.
- **Custom Content Warning:** Any manual Admin edits to those 5 text/JSON fields on seeded CBSE concepts will be overwritten by `refresh_content=true`.

---

## 5. Question-Bank Synchronization Analysis

Endpoint: `POST /api/v1/admin/syllabus/initialize-cbse-10-questions/{class_id}` (`question_seed_service.py`)

- **Source Inventory:** `400` questions (`196` `MATH-10`, `204` `SCI-10`; exact `4` per concept across `100` concepts).
- **Existing Questions:** Preserves all `18` Chapter 1 base prompts and any existing custom/AI questions (`33` currently in DB).
- **Archived Questions:** `existing_set` loads `(concept_id, prompt)` across **all** `Question` rows without filtering `is_active`, so archived questions are **not** duplicated or reactivated.

---

## 6. Idempotency Findings

- **Curriculum Expansion:** Truly idempotent (`select` before `insert`; `refresh_content=true` updates in place).
- **Question Seeding:** Application-level idempotency via `existing_set = {(cid, prompt)}`. Because `public.questions` has no database `UNIQUE (concept_id, prompt)` constraint, concurrent duplicate requests should be avoided (run once sequentially).

---

## 7. Existing Student Data Protection

- Neither endpoint deletes or modifies `student_profiles`, `teacher_profiles`, `parent_profiles`, `student_subject_mappings`, `student_chapter_mastery`, `test_attempts`, `test_attempt_questions`, `student_question_exposure`, `topic_doubts`, `topic_doubt_messages`, `ai_doubt_sessions`, `notifications`, or grading records.

---

## 8. Migration 0014 Decision and Dependencies

- **Required for Phase 23B Sync:** Migrations `0001–0013` only.
- **Migration 0014:** **Not required** for curriculum/question synchronization and remains **separate** pending explicit production-hardening approval.
- **SQL Seeds (`0003`, `0004`):** Not needed if running the FastAPI Admin endpoints (both use `ON CONFLICT DO NOTHING` for fresh SQL environments).

---

## 9. Rollback and Recovery Plan

1. **Pre-Sync Backup:** Create a Supabase Dashboard database backup / `pg_dump` snapshot of `public` (`subjects`, `chapters`, `concepts`, `questions`, `question_options`) before running Phase 23B.
2. **Partial Execution Detection:** Compare post-sync counts against expected targets (`28` chapters, `100` concepts, `>= 400` questions).
3. **Safe Recovery:** Restore from the pre-sync snapshot if needed. **Do not** run blind `DELETE FROM public.questions` because existing `test_attempts` / `test_attempt_questions` reference existing question IDs.

---

## 10. Dry-Run Capability Assessment

- `expand-cbse-10` and `initialize-cbse-10-questions` do **not** currently expose a `?dry_run=true` mode (both call `db.commit()`).
- If a read-only dry-run is desired later, add a `dry_run: bool = False` flag that executes `db.flush()` + summary computation followed by `db.rollback()`.

---

## 11. Post-Synchronization Verification Queries

Run read-only after approved Phase 23B sync:

```sql
-- 1. Chapters & Concepts per Subject
SELECT s.code, count(DISTINCT ch.id) AS chapters, count(c.id) AS concepts
FROM public.subjects s
LEFT JOIN public.chapters ch ON ch.subject_id = s.id AND ch.is_active = TRUE
LEFT JOIN public.concepts c ON c.chapter_id = ch.id AND c.is_active = TRUE
WHERE s.code IN ('MATH-10', 'SCI-10')
GROUP BY s.code;

-- 2. Active Questions per Subject & Concepts with < 4 Questions
SELECT s.code, count(q.id) AS active_questions
FROM public.subjects s
JOIN public.chapters ch ON ch.subject_id = s.id
JOIN public.concepts c ON c.chapter_id = ch.id
JOIN public.questions q ON q.concept_id = c.id AND q.is_active = TRUE
WHERE s.code IN ('MATH-10', 'SCI-10')
GROUP BY s.code;
```

Expected targets: `MATH-10` (`14` chapters, `49` concepts, `>= 196` active questions), `SCI-10` (`14` chapters, `51` concepts, `>= 204` active questions), `400+` total active questions (`>= 4` per concept).

---

## 12. Security and Authorization Findings

- `expand-cbse-10` and `initialize-cbse-10-questions` both enforce `Depends(require_roles("admin"))` before any DB writes.
- Frontend `.env` files contain only public `SUPABASE_URL` and publishable/anon keys; `DATABASE_URL` and `GEMINI_API_KEY` remain backend-only.

---

## 13. Explicit Blockers & Required Preconditions

1. **Environment Confirmation:** `APP_ENV` is `development` on `ldxswkcqmxomyifqnwyl.supabase.co` with existing test data (`16` attempts, `33` questions). Confirm this is the intended staging target.
2. **Pre-Sync Snapshot:** Take a Supabase backup before executing `refresh_content=true` and `initialize-cbse-10-questions`.

---

## 14. Final Readiness Decision

**`READY WITH REQUIRED PRECONDITIONS`** — Safe to proceed to Phase 23B once the target environment (`ldxswkcqmxomyifqnwyl`) is confirmed and a pre-sync backup is taken.
