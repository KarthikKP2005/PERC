# PERC — Phase 30C.0: Fresh Mumbai Staging Environment Preflight

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Target New Staging Project:** `ytogxunxzpqofpdlwlbe`  
**Project URL:** `https://ytogxunxzpqofpdlwlbe.supabase.co`  
**Region:** Mumbai (`ap-south-1`)  
**Plan:** Supabase Free  
**Mode:** STRICTLY READ-ONLY PREFLIGHT (zero writes, zero migrations applied, zero settings changed)  
**Final Decision:** **BLOCKED — Project state or deployment safety cannot be established.**

---

## 1. Executive Decision

**`BLOCKED — Project state or deployment safety cannot be established.`**

The local repository inspection, full migration dependency map (`0001`–`0016`), staging manifest, required env-variable inventory (names only), and Free-tier backup/rollback plan are **complete**.

However, **no live read-only connection, CLI session, plugin account, or browser Dashboard access exists for the new Mumbai project `ytogxunxzpqofpdlwlbe` yet**. All three local `.env` files still point to the original project (`ldxswkcqmxomyifqnwyl`). Per strict rule #10 (*"Do NOT assume the new project is empty without verifying it"*), live verification of `ytogxunxzpqofpdlwlbe` is **`UNVERIFIED`** until the owner executes the read-only SQL check in §4 (or provides authorized read-only staging access).

**Untouched projects confirmed:** Neither `ldxswkcqmxomyifqnwyl` (original) nor `inflndryszjyyqndbfiy` (Ireland) was connected to or modified during Phase 30C.0.

---

## 2. Project Identity, Region & Current Local Config State

| Attribute | Value | Verified? |
|---|---|---|
| **New Staging Project Ref** | `ytogxunxzpqofpdlwlbe` | Provided in brief |
| **Project URL** | `https://ytogxunxzpqofpdlwlbe.supabase.co` | Provided in brief |
| **Region** | Mumbai (`ap-south-1`) | Provided in brief |
| **Plan** | Supabase Free *(no automated daily backups or PITR)* | Provided in brief |
| **Local `apps/backend/.env` ref** | Points to `ldxswkcqmxomyifqnwyl` (`mumbai=False, orig=True, ireland=False`) | Verified locally (no secrets read/printed) |
| **Local `apps/admin/.env` ref** | Points to `ldxswkcqmxomyifqnwyl` (`mumbai=False, orig=True, ireland=False`) | Verified locally |
| **Local `apps/mobile/.env` ref** | Points to `ldxswkcqmxomyifqnwyl` (`mumbai=False, orig=True, ireland=False`) | Verified locally |
| **Process env vars matching Supabase/PG/Mumbai** | None | Verified locally |
| **`supabase` CLI / Plugin / Chrome DevTools** | Unavailable (`supabase` CLI not installed; no plugin accounts; Chrome remote debugging disabled) | Verified locally |

---

## 3. Initial Mumbai Database State (ALL `UNVERIFIED` Until Inspected)

| Catalog Check | Status | Reason |
|---|---|---|
| PostgreSQL version | **`UNVERIFIED`** | No read-only access to `ytogxunxzpqofpdlwlbe` yet |
| Current database & role identity | **`UNVERIFIED`** | No read-only access yet |
| Existing `public` tables (confirm count = `0`) | **`UNVERIFIED`** | Cannot assume empty without live query |
| Existing custom functions & triggers in `public` | **`UNVERIFIED`** | Cannot verify without live query |
| Existing RLS policies in `public` & `storage` | **`UNVERIFIED`** | Cannot verify without live query |
| Storage buckets & `storage.objects` ownership | **`UNVERIFIED`** | Cannot verify without live query |
| `supabase_migrations.schema_migrations` table & versions | **`UNVERIFIED`** | Cannot verify without live query |
| Default privileges (`pg_default_acl`) & role memberships | **`UNVERIFIED`** | Cannot verify without live query |
| `pgcrypto` extension status & `extensions` schema | **`UNVERIFIED`** | Cannot verify without live query |

---

## 4. Read-Only SQL Verification Script for Mumbai *(Owner Runs in Dashboard SQL Editor — Zero Writes)*

```sql
BEGIN TRANSACTION READ ONLY;

SELECT current_database() AS db_name,
       current_user AS cur_user,
       session_user AS sess_user,
       current_setting('server_version') AS pg_version,
       current_setting('transaction_read_only') AS tx_read_only;

SELECT tablename, tableowner, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename;

SELECT p.proname, pg_get_function_identity_arguments(p.oid) AS args, pg_get_userbyid(p.proowner) AS owner
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'public'
ORDER BY p.proname;

SELECT c.relname AS tbl, t.tgname
FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND NOT t.tgisinternal
ORDER BY c.relname, t.tgname;

SELECT schemaname, tablename, policyname, cmd
FROM pg_policies
WHERE schemaname IN ('public', 'storage')
ORDER BY schemaname, tablename, policyname;

SELECT id, name, public FROM storage.buckets ORDER BY id;

SELECT n.nspname, c.relname, pg_get_userbyid(c.relowner) AS owner_role
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'storage' AND c.relkind = 'r'
ORDER BY c.relname;

SELECT version, name FROM supabase_migrations.schema_migrations ORDER BY version;

SELECT COALESCE(n.nspname, '<GLOBAL>') AS schema_name,
       pg_get_userbyid(d.defaclrole) AS defacl_owner,
       d.defaclobjtype AS obj_type,
       array_to_string(d.defaclacl, ', ') AS acl
FROM pg_default_acl d LEFT JOIN pg_namespace n ON n.oid = d.defaclnamespace
ORDER BY 1, 2, 3;

SELECT r.rolname AS parent_role, m.rolname AS member_role, am.set_option, am.inherit_option
FROM pg_auth_members am
JOIN pg_roles r ON r.oid = am.roleid
JOIN pg_roles m ON m.oid = am.member
WHERE r.rolname IN ('supabase_storage_admin', 'supabase_admin', 'service_role', 'authenticated', 'anon')
   OR m.rolname IN ('postgres', 'supabase_storage_admin', 'dashboard_user')
ORDER BY 1, 2;

SELECT extname, extversion, n.nspname AS ext_schema
FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace
WHERE extname = 'pgcrypto';

ROLLBACK;
```

---

## 5. Local Migration Dependency Map (`0001`–`0016`)

**All `16` canonical files are unmodified, contain NO `CREATE INDEX CONCURRENTLY`, and have NO internal `BEGIN; ... COMMIT;` wrappers** — therefore each step MUST be wrapped in an explicit `BEGIN; ... COMMIT;` transaction with `ON_ERROR_STOP=1`.

| Order | Migration File | Key Objects Created / Altered | External Dependencies | Fresh-Project Compatibility Notes |
|---:|---|---|---|---|
| 1 | `0001_initial_schema.sql` (`439` lines) | `pgcrypto` ext, `set_updated_at()`, `28` `public` tables | `pgcrypto` *(comment only for `auth.users` — zero runtime `auth.*` or `storage.*` refs)* | **Safe once emptiness verified.** Verify `pgcrypto` already exists in `extensions` schema so `CREATE EXTENSION IF NOT EXISTS pgcrypto` succeeds cleanly. |
| 2 | `0002_rls_policies.sql` (`308` lines) | RLS enabled on `28` tables, `5` helpers, `47` policies | `0001`, `auth.uid()` | Safe on fresh Supabase (`auth.uid()` built-in). |
| 3 | `0003_storage_buckets.sql` (`25` lines) | Bucket `learning-materials` (`public=FALSE`), `3` `storage.objects` policies | `0002`, `storage.buckets`, `storage.objects`, `auth.uid()` | **Storage ownership caveat:** `storage.objects` policies require Storage-owner / elevated channel (Dashboard SQL Editor or `supabase_storage_admin` with `auth` `USAGE`). |
| 4 | `0004_rls_hardening.sql` (`207` lines) | `3` subject helpers, `10` policies *(contains **F-01** until `0014` Part A fixes it)* | `0001`, `0002`, `auth.uid()` | Safe in sequence; do **not** stop at `0004` — must proceed through `0014` Part A. |
| 5 | `0005_storage_and_user_fk_hardening.sql` (`48` lines) | `fk_users_auth_users` (`REFERENCES auth.users(id)`), replaces `storage.objects` `SELECT` policy | `0001`–`0004`, `auth.users` (`REFERENCES`), `storage.objects` (owner) | **Dual privilege caveat:** requires `REFERENCES` on `auth.users` AND Storage policy DDL authority. |
| 6 | `0006_postgres_role_grants.sql` (`18` lines) | `GRANT`s + `ALTER DEFAULT PRIVILEGES` (`authenticated` CRUD, `service_role` ALL) | `0001`–`0005` | Sets broad defaults for `0007`–`0013` until tightened by `0014` Part A §7. |
| 7 | `0007_topic_doubts.sql` (`61` lines) | `topic_doubts`, `6` policies, `1` trigger | `0001`, `0002`, `0006` | Safe in sequence. |
| 8 | `0008_ai_doubt_sessions.sql` (`81` lines) | `ai_doubt_sessions`, `ai_doubt_messages`, `4` policies, `1` trigger | `0001`, `0002`, `0006` | Safe in sequence. |
| 9 | `0009_doubt_expiry_and_mark_read.sql` (`48` lines) | `topic_doubts` cols, `guard_topic_doubts_student_update()`, `1` trigger, `1` policy | `0007`, `auth.uid()` | Safe in sequence. |
| 10 | `0010_student_board_and_archive_support.sql` (`58` lines) | `student_profiles` board cols, checks, indexes | `0001` | Safe in sequence. |
| 11 | `0011_doubt_threads_escalation_and_soft_expiry.sql` (`173` lines) | `topic_doubt_messages`, `5` policies, updated guard fn | `0007`, `0009`, `auth.uid()` | Safe in sequence. |
| 12 | `0012_chapter_mastery_and_progression.sql` (`190` lines) | `test_attempt_questions`, `student_chapter_mastery`, `2` policies, `1` trigger | `0001`, `0002`, `0006` | Safe in sequence. |
| 13 | `0013_question_exposure_and_adaptive_revision.sql` (`67` lines) | `student_question_exposure`, `1` policy, `1` trigger | `0001`, `0012`, `0006` | Safe in sequence. |
| 14a | **`0014` Part A** (`public` only; lines `1–454`, `537–566`, `66` stmts) | `7` helpers, `13` policies, `guard_notifications_recipient_update()` + trigger, `idx_learning_materials_storage_path`, §7 `REVOKE`/`GRANT` + `postgres` `DEFAULT PRIVILEGES` | `0001`–`0013` | Safe as `postgres`; **fixes F-01**, `MAINTAIN`, `anon` excess grants, and `0006` defaults. |
| 14b | **`0014` Part B** (`storage.objects` only; lines `456–535`, `4` stmts) | Replaces `INSERT`/`UPDATE` policies on `storage.objects` with active-chapter + co-teacher overwrite guards | **`0014` Part A** + `storage.objects` owner + `auth` `USAGE` | **Requires Storage-owner / elevated channel.** |
| 15 | `0015_staff_and_curriculum_rls_hardening.sql` (`724` lines) | Fail-fast guard, `is_current_teacher_profile(UUID)`, `38` policies | **`0014` Part A** (`is_teacher_of_student_subject`) | Safe as `postgres`; enforces precondition guard. |
| 16 | `0016_remaining_rls_hardening.sql` (`427` lines) | Fail-fast guard, `is_teacher_mapped_to_current_viewer(UUID)`, `15` policies, pinned `set_updated_at()`, `REVOKE EXECUTE` from `PUBLIC, anon` | **`0014` Part A + `0015`** | Safe as `postgres`; enforces precondition guard. |

**Expected end state (verified on local PG17):** `35` `public` tables (`35/35` RLS enabled), `102` `public` policies, `3` `storage.objects` policies (`2` with `WITH CHECK`), `14` PERC custom functions (`PUBLIC`/`anon` `EXECUTE` = `false`), `1` private Storage bucket (`learning-materials`, `public = false`), `idx_learning_materials_storage_path` present, `anon` `0/35` CRUD/`MAINTAIN`.

**Canonical `0001`–`0016` SHA-256 Checksums:** Documented verbatim in [PHASE_30B_STAGING_DEPLOYMENT_PREPARATION_REPORT.md](file:///c:/Client/PERC/docs/PHASE_30B_STAGING_DEPLOYMENT_PREPARATION_REPORT.md) §6.2; `0014` Part A/B split checksums in §2.

**Seed Scripts (Separate from Migrations — Do NOT Auto-Run in Phase 30C.1):**
- `supabase/seed/0001_day1_roles_template.sql` (`1,545` B)
- `supabase/seed/0002_cbse_class10_syllabus.sql` (`9,455` B)
- `supabase/seed/0003_cbse_class10_questions.sql` (`4,150` B)
- `supabase/seed/0004_cbse_class10_full_curriculum.sql` (`315,777` B)

---

## 6. Required Environment Configuration (Variable Names Only — Zero Values)

*(Do NOT copy credentials from `ldxswkcqmxomyifqnwyl` or `inflndryszjyyqndbfiy`. Configure fresh staging values for `ytogxunxzpqofpdlwlbe` only when authorized.)*

- **Backend (`apps/backend/.env`):** `APP_NAME`, `APP_ENV` *(set `staging`)*, `API_V1_PREFIX`, `DATABASE_URL` *(Mumbai pooler/direct)*, `SUPABASE_URL` *(`https://ytogxunxzpqofpdlwlbe.supabase.co`)*, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `SUPABASE_JWT_AUDIENCE`, `SUPABASE_ALLOW_HS256`, `CORS_ORIGINS`, `MIN_ATTEMPTS_FOR_CLASSIFICATION`, `MASTERY_STRONG_MIN`, `MASTERY_DEVELOPING_MIN`, `MASTERY_IMPROVEMENT_MIN`, `GEMINI_API_KEY`, `GEMINI_QUESTION_GEN_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `AI_DOUBT_RATE_LIMIT_PER_HOUR`, `AI_DOUBT_MAX_CONTEXT_MESSAGES`, `AI_DOUBT_MAX_MESSAGE_LENGTH`.
- **Admin (`apps/admin/.env`):** `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.
- **Mobile (`apps/mobile/.env`):** `EXPO_PUBLIC_API_BASE_URL`, `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`.

---

## 7. Storage Setup & Post-Deploy RLS Verification Requirements

- **Storage Setup:**
  1. Bucket `learning-materials` must be **private** (`public = false`) — created by `0003_storage_buckets.sql`.
  2. All `3` `storage.objects` policies (`SELECT` from `0005`; `INSERT` & `UPDATE` from `0014` Part B) must be active with `with_check` populated on both `INSERT` and `UPDATE`.
  3. Confirm whether Mumbai's `supabase_storage_admin` role needs `USAGE` on schema `auth` or whether the Dashboard Storage Policies UI / SQL Editor executes cleanly under platform elevation.
- **RLS Verification Requirements (post-deploy on Mumbai staging):**
  1. Read-only catalog checks: `35/35` RLS, `102` `public` policies, `0` duplicate/restrictive policies, `3` `storage.objects` policies (`2` `with_check`), `anon` `0/35` CRUD/`MAINTAIN`, `14/14` custom functions `PUBLIC`/`anon` `EXECUTE = false`, `learning_materials.is_published = true` in `pg_policies.qual`.
  2. Fresh staging Auth test accounts (`admin`, `teacher` x2, `student` x2, `parent`, `inactive`) exercising positive & negative HTTP/PostgREST + Storage checks (own vs cross-student, cross-teacher, cross-subject, inactive user, `anon`, unpublished material, co-teacher overwrite).

---

## 8. Free-Tier Backup & Rollback Plan

Supabase **Free tier does NOT provide automated daily backups or Point-in-Time Recovery (PITR)**.

1. **Before every migration step:** Wrap SQL in explicit `BEGIN; ... COMMIT;` with `ON_ERROR_STOP=1` so any failure rolls back **100% atomically** (`0` migrations use `CREATE INDEX CONCURRENTLY`).
2. **Offline manual backups (no PITR substitute):** Before applying data/seeds or subsequent changes, run an offline `pg_dump --schema-only --schema=public --schema=storage` and (once test data exists) `pg_dump --data-only` stored encrypted outside Git.
3. **Fresh staging recovery advantage:** While Mumbai staging contains **zero production/user data**, a catastrophic schema mistake can be recovered cleanly via manual rollback SQL or dropping/recreating the fresh staging schema — **never** run `supabase db reset` against `ldxswkcqmxomyifqnwyl` or `inflndryszjyyqndbfiy`.
4. **Upgrade trigger:** Before converting any Supabase project to **Production** with real students, upgrade to a plan with automated backups / PITR.

---

## 9. Unresolved Blockers Before Phase 30C.1

1. **`UNVERIFIED` live Mumbai state:** Run the §4 read-only SQL script on `ytogxunxzpqofpdlwlbe` (or provide read-only staging access) to prove it is fresh/empty and check PG version, `pgcrypto`, `storage.objects` owner, `schema_migrations`, default ACLs, and role memberships.
2. **Storage policy DDL channel (`0003`, `0005`, `0014` Part B):** Confirm on `ytogxunxzpqofpdlwlbe` whether the Dashboard SQL Editor / Storage Policies UI can create `storage.objects` policies referencing `auth.uid()` (and `auth.users` FK in `0005`).
3. **Separate staging `.env` setup (post-approval):** Do not overwrite original `.env` files silently; plan separate staging env configs pointing to `ytogxunxzpqofpdlwlbe` only when authorized.
4. **Free-tier backup acknowledgment:** Confirm owner accepts manual `pg_dump` + transactional rollback in lieu of automated backups/PITR for Mumbai staging.

---

## 10. Final Safety Confirmation

- **Zero migrations applied** (none of `0001`–`0016` executed anywhere).
- **Zero database writes** (no connections opened to `ytogxunxzpqofpdlwlbe`, `ldxswkcqmxomyifqnwyl`, or `inflndryszjyyqndbfiy`).
- **Zero tables, policies, functions, triggers, or Storage buckets created/modified.**
- **Zero `supabase db push`, `db reset`, or `db repair` commands run.**
- **Zero production credentials copied and zero secrets/keys/connection strings printed.**
- **Zero source/migration/env files edited.**
- **Zero Git operations, deployments, automatic schema deployment changes, or Gemini API calls.**

Stopped after creating this preflight report. Do not begin Phase 30C.1 until Mumbai's read-only catalog state (§4) is verified and explicit approval is given.
