# PERC — Phase 30C.1: Fresh Mumbai Staging Migration Execution Plan

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICTLY READ-ONLY ANALYSIS (zero hosted connections, zero SQL executed, zero source/env edits)  
**Target Fresh Staging Project:** `ytogxunxzpqofpdlwlbe` (Mumbai `ap-south-1`, Supabase Free, PostgreSQL `17.12`)  
**Final Decision:** **READY WITH SPECIFIC BLOCKERS.**

---

## 1. Executive Summary & Decision

**`READY WITH SPECIFIC BLOCKERS.`**

Based on the verified fresh Mumbai staging environment (`PG 17.12`, `0` `public` tables, `supabase_migrations` absent, `5` extensions pre-installed including `pgcrypto`, `postgres` holds `CREATE`/`USAGE` on `public` and `REFERENCES` on `auth.users`), **all `public`-schema migration work (`0001`, `0002`, `0004`, `0005` FK part, `0006`–`0013`, `0014` Part A, `0015`, `0016`) is technically ready and executable as `postgres` inside explicit transactions**.

**Specific Blockers Preventing Single-Pass End-to-End Execution:**
1. **Storage Policy DDL (`0003` policies, `0005` `SELECT` policy, `0014` Part B `INSERT`/`UPDATE` policies) — `BLOCKED` under SQL Editor `postgres`:** All `10` `storage.*` tables are owned by `supabase_storage_admin`. `postgres` is not a superuser and is not a member of `supabase_storage_admin` or `supabase_admin`. Supported alternative required: **Supabase Dashboard → Storage → Policies UI** (verify acceptance of `EXISTS` + `split_part` + `auth.uid()` expressions) or **Supabase Support**.
2. **Bucket Creation Privilege Check (`0003` line 5 `INSERT INTO storage.buckets`) — `VERIFY FIRST`:** Before running the `INSERT`, confirm read-only whether `postgres` holds `INSERT` on `storage.buckets` (or create private bucket `learning-materials` via **Dashboard → Storage → New bucket**, `public = false`).
3. **Free-Tier Backup Readiness — `PRECONDITION`:** Supabase Free provides **no automated daily backups and no PITR**. Confirm offline `pg_dump` tooling and local PG17 restore rehearsal workflow before loading test/staging data.

*Canonical migrations `0001`–`0016` remain completely untouched. No hosted connections or edits occurred.*

---

## 2. Complete Migration Inventory (`0001`–`0016`)

**Repository-wide invariants:**
- **Internal transaction wrappers (`BEGIN;`/`COMMIT;`):** **`NONE`** — operator **must** wrap every executed migration step in `BEGIN; ... COMMIT;` with `ON_ERROR_STOP=1`.
- **Non-transactional DDL (`CREATE INDEX CONCURRENTLY`, `VACUUM`):** **`NONE`** — all `16` migrations are 100% atomic inside explicit transactions.
- **Platform-managed objects touched:**
  - `extensions`: `pgcrypto` (already installed on Mumbai; `IF NOT EXISTS` is a safe no-op).
  - `auth.users`: referenced by FK `fk_users_auth_users` in `0005` (`postgres` has `REFERENCES` on `auth.users` — **verified**).
  - `storage.buckets`: `INSERT ... ON CONFLICT DO NOTHING` in `0003` (`learning-materials`, `public = FALSE`).
  - `storage.objects`: RLS policies in `0003`, `0005`, and `0014` Part B (**owned by `supabase_storage_admin`**).

| # | File | Lines | Objects Created / Altered | Storage Stmts | `auth.*` Refs | Idempotent? | Required Role |
|---:|---|---:|---|---|---|---|---|
| 1 | `0001_initial_schema.sql` | `439` | `pgcrypto` ext, `set_updated_at()`, `28` tables, `12` indexes, `28` dynamic `updated_at` triggers | None | Comment only | **NO** (`28` `CREATE TABLE`, `12` `CREATE INDEX`, `28` `CREATE TRIGGER`) | `postgres` |
| 2 | `0002_rls_policies.sql` | `308` | RLS on `28` tables, `5` helper fns, `47` policies | None | `auth.uid()` (`18`) | **NO** (`47` `CREATE POLICY` w/o `DROP IF EXISTS`) | `postgres` |
| 3 | `0003_storage_buckets.sql` | `25` | `learning-materials` bucket (`public=FALSE`), `3` `storage.objects` policies | **4 stmts** (L5 bucket `INSERT`; L10, L14, L21 policies) | `auth.uid()` (`1`) | **NO** (`3` `CREATE POLICY` w/o `DROP IF EXISTS`; bucket insert has `ON CONFLICT`) | **Split:** Bucket via UI/`postgres` (verify); policies **BLOCKED** under `postgres` |
| 4 | `0004_rls_hardening.sql` | `207` | `3` subject helper fns, `10` policies *(contains **F-01** until `0014` Part A)* | None | `auth.uid()` (`11`) | **NO** (`10` `CREATE POLICY` w/o `DROP IF EXISTS`) | `postgres` |
| 5 | `0005_storage_and_user_fk_hardening.sql` | `48` | `fk_users_auth_users` (`DO $$` guarded), replaces `storage.objects` `SELECT` policy | **3 refs** (L21 `DROP`, L24 `CREATE`, L33 `objects.name`) | `auth.users` FK (`1`) | **PARTIAL** (FK yes; policy no `DROP IF EXISTS` for new name) | **Split:** FK = `postgres` (**OK**); policy **BLOCKED** under `postgres` |
| 6 | `0006_postgres_role_grants.sql` | `18` | `GRANT`s + `ALTER DEFAULT PRIVILEGES` (`authenticated` CRUD, `service_role` ALL) | None | None | **YES** | `postgres` |
| 7 | `0007_topic_doubts.sql` | `61` | `topic_doubts`, `3` idx, `6` policies, `1` trigger | None | None | **YES** | `postgres` |
| 8 | `0008_ai_doubt_sessions.sql` | `81` | `ai_doubt_sessions`, `ai_doubt_messages`, `4` idx, `4` policies, `1` trigger | None | None | **YES** | `postgres` |
| 9 | `0009_doubt_expiry_and_mark_read.sql` | `48` | `topic_doubts` col, `1` idx, `guard_topic_doubts_student_update()`, `1` trigger, `1` policy | None | `auth.uid()` (`1`) | **YES** | `postgres` |
| 10 | `0010_student_board_and_archive_support.sql` | `58` | `student_profiles` `2` cols, `3` idx, `2` `CHECK` constraints | None | None | **NO** (`2` unguarded `ADD CONSTRAINT`) | `postgres` |
| 11 | `0011_doubt_threads_escalation_and_soft_expiry.sql` | `173` | `topic_doubt_messages`, `7` cols, `5` idx, `2` `CHECK`s (`DO $$`), guard fn update, `5` policies | None | `auth.uid()` (`3`) | **YES** | `postgres` |
| 12 | `0012_chapter_mastery_and_progression.sql` | `190` | `test_attempt_questions`, `student_chapter_mastery`, `8` cols, `4` idx, `4` `CHECK`s (`DO $$`), `2` policies, `1` trigger | None | None | **YES** | `postgres` |
| 13 | `0013_question_exposure_and_adaptive_revision.sql` | `67` | `student_question_exposure`, `1` col, `3` idx, `1` policy, `1` trigger | None | None | **YES** | `postgres` |
| 14 | `0014_security_and_rls_hardening.sql` | `566` | **Part A (`66` stmts):** `7` active helpers, `13` policies, notification guard fn + trigger, `idx_learning_materials_storage_path`, §7 `REVOKE`/`GRANT` + `postgres` `DEFAULT PRIVILEGES`. **Part B (`4` stmts):** `2` `storage.objects` policies (`INSERT`/`UPDATE`). | **Part B only** (L456–535) | `auth.uid()` (`18`) | **YES** (both parts) | **Split:** Part A = `postgres` (**OK**); Part B **BLOCKED** under `postgres` |
| 15 | `0015_staff_and_curriculum_rls_hardening.sql` | `724` | Precondition guard (`0014`), `is_current_teacher_profile(UUID)`, `38` policies | None | `auth.uid()` (`1`) | **YES** | `postgres` |
| 16 | `0016_remaining_rls_hardening.sql` | `427` | Precondition guard (`0014`+`0015`), `is_teacher_mapped_to_current_viewer(UUID)`, `15` policies, pinned `set_updated_at()`, `REVOKE EXECUTE` from `PUBLIC, anon` | None | `auth.uid()` (`14`) | **YES** | `postgres` |

---

## 3. Storage Execution Feasibility Analysis (`0003`, `0005`, `0014` Part B)

### 3.1 Exact Statements Requiring Storage-Owner Authority

| Migration | Lines | Statement | Under SQL Editor `postgres` | Why |
|---|---|---|---|---|
| `0003` | `5–7` | `INSERT INTO storage.buckets (id, name, public) VALUES ('learning-materials', 'learning-materials', FALSE) ON CONFLICT (id) DO NOTHING;` | **Verify `INSERT` grant** *(or create via Dashboard UI)* | DML, not DDL — works only if `postgres` has `INSERT` on `storage.buckets` and passes RLS on `storage.buckets` (`postgres` has `BYPASSRLS` on `ldxswkcqmxomyifqnwyl`, verify on Mumbai). |
| `0003` | `9–25` | `3` `CREATE POLICY` on `storage.objects` (`SELECT`, `INSERT`, `UPDATE`) | **`BLOCKED`** | `storage.objects` owned by `supabase_storage_admin`; `postgres` is not a member. **Also superseded by `0005` + `0014` Part B — do NOT deploy `0003`'s broad policies directly if creating final policies via UI!** |
| `0005` | `6–18` | `ALTER TABLE public.users ADD CONSTRAINT fk_users_auth_users FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE;` | **`EXECUTABLE`** | `postgres` owns `public.users` and **verified** to hold `REFERENCES` on `auth.users` on Mumbai. |
| `0005` | `21–47` | `DROP POLICY` + `CREATE POLICY "Scoped users can read authorized learning materials"` on `storage.objects` | **`BLOCKED`** | `storage.objects` owned by `supabase_storage_admin`. |
| `0014` Part B | `456–535` | `DROP POLICY` + `CREATE POLICY` for `"Admins and Teachers can upload learning materials"` (`INSERT`) and `"Admins and Teachers can update learning materials"` (`UPDATE`) on `storage.objects` | **`BLOCKED`** | `storage.objects` owned by `supabase_storage_admin`; prior PG17 tests also showed `supabase_storage_admin` needs `USAGE` on schema `auth` to create policies calling `auth.uid()`. |

### 3.2 Supported Supabase Mechanisms for Fresh Mumbai Storage Policies

1. **Recommended — Supabase Dashboard → Storage → Buckets & Policies UI:**
   - Create private bucket `learning-materials` (`public = false`).
   - Create the **final `3` hardened policies directly** (avoiding temporarily exposing `0003`'s broad policies):
     - **`SELECT`:** `"Scoped users can read authorized learning materials"` (`0005` lines `24–47` verbatim `USING` expression).
     - **`INSERT`:** `"Admins and Teachers can upload learning materials"` (`0014` Part B `WITH CHECK` expression).
     - **`UPDATE`:** `"Admins and Teachers can update learning materials"` (`0014` Part B `USING` and `WITH CHECK` expressions).
   - *Limitation to test:* Confirm the UI accepts `EXISTS (...)` + `split_part(storage.objects.name, '/', 1)` + `auth.uid()` without schema permission errors.
2. **Fallback — Supabase Support Request:** If the Dashboard UI rejects the expressions (e.g., `permission denied for schema auth` or `must be owner of relation objects`), request Supabase Support to apply the exact `3` policies verbatim via their authorized platform channel.
3. **Prohibited:** Unauthorized `SET ROLE`, `ALTER TABLE storage.objects OWNER TO ...`, superuser escalation, or weakening Storage policies to bypass ownership.

---

## 4. Default Privilege Security Analysis (Fresh Mumbai)

- **Which role creates objects during deployment?** **`postgres`** creates **all `35/35` `public` tables, all indexes, all triggers, and all `14` custom functions** during `0001`–`0016`.
- **Which default ACL governs newly created `public` tables?** **`postgres`'s `pg_default_acl`** (NOT `supabase_admin`'s):
  - `0006` sets `postgres` defaults to grant `SELECT, INSERT, UPDATE, DELETE` to `authenticated` and `ALL` to `service_role` (needed while `0007`–`0013` are applied).
  - **`0014` Part A §7 adequately hardens both existing and future `postgres`-created tables:** revokes `INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES, MAINTAIN` from `PUBLIC, anon`; revokes `TRUNCATE, TRIGGER, REFERENCES, MAINTAIN` from `authenticated`; resets `ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public` to revoke all privileges from `PUBLIC, anon, authenticated` on future tables; and explicitly preserves least-privilege access on `notifications` (`SELECT, UPDATE`), `topic_doubt_messages` (`SELECT, INSERT`), and 8 server-only tables (`SELECT`).
  - **`0016` §G-07** revokes `EXECUTE` from `PUBLIC, anon` on all `12` pre-`0015` functions (matching `0015`/`0016` helpers = **`14/14` functions secured**).
- **Future `supabase_admin`-created objects:** Remain a **LOW-to-MEDIUM residual risk** outside `postgres`'s control (`0` PERC tables/functions are created by `supabase_admin`). Remediating `supabase_admin` defaults is optional and requires Supabase Support / `supabase_admin`.
- **Storage defaults (`storage.objects`):** Do **NOT** revoke platform grants to `anon`, `authenticated`, `postgres`, or `service_role` on `storage.objects` — Supabase Storage API depends on those table-level grants, and **RLS (`10/10` enabled) + the `3` hardened policies enforce row-level isolation**.

---

## 5. Fresh Database Migration Tracking Strategy

- **Repository state:** **No `supabase/config.toml` exists** anywhere in `C:\Client\PERC`.
- **Mumbai state:** `supabase_migrations` schema does **not** exist yet.
- **Why NOT `db push`, `db repair`, or `db reset`:** Local `.env` files currently point to `ldxswkcqmxomyifqnwyl` (NOT Mumbai), `supabase` CLI is not installed locally, and `0003`/`0005`/`0014` Part B require Storage-owner handling that raw `db push` cannot guarantee cleanly.
- **Recommended Strategy:**
  1. **During initial Mumbai deployment:** Execute the approved ordered SQL steps manually with explicit `BEGIN; ... COMMIT;` transactions and maintain an **offline deployment ledger** (date, step #, migration filename, SHA-256, executing role, verification output).
  2. **Post-deployment (optional separate phase):** Once `0001`–`0016` + all `3` Storage policies are deployed and verified, optionally initialize `supabase/config.toml` strictly linked to `ytogxunxzpqofpdlwlbe` and explicitly baseline `supabase_migrations.schema_migrations` (`0001`–`0016`) *without* re-running any SQL.

---

## 6. Free-Tier Backup & Restore Rehearsal Strategy

Supabase **Free tier provides NO automated daily backups and NO Point-in-Time Recovery (PITR)**.

| Mechanism | Available on Free Tier? | Purpose & Exact Procedure |
|---|---|---|
| **Logical backup (`pg_dump`)** | **Yes (manual, offline)** | Run `pg_dump --schema-only --schema=public` and `pg_dump --data-only --schema=public` (plus catalog SQL snapshot of `storage.buckets`, `storage.objects` metadata, `pg_policies`, `pg_proc`, `pg_default_acl`, `pg_trigger`) into an encrypted folder **outside Git**. Repeat after schema rollout and before any seed/data batch. |
| **Restore verification (rehearsal)** | **Yes (local PG17)** | Restore the logical dump into a **disposable local PostgreSQL 17 database** and verify: `35` `public` tables, `35/35` RLS, `102` `public` policies, `14` custom functions, row counts match source. *(An untested backup is NOT a verified backup.)* |
| **Point-in-Time Recovery (PITR)** | **NO** | **Unavailable on Supabase Free.** Must be upgraded to Pro + PITR add-on before hosting real production student data. |

*Pre-data safety note:* While Mumbai staging contains **zero real/production data**, an error in a non-committed transaction rolls back atomically; a post-commit error is reversed via targeted rollback SQL or rebuilding the fresh staging schema.

---

## 7. Ordered Deployment Plan (`0001`–`0016` on Fresh Mumbai `ytogxunxzpqofpdlwlbe`)

**Every SQL execution step below MUST be wrapped in `BEGIN; ... COMMIT;` with `ON_ERROR_STOP=1`.**

| Step | Migration / Scope | Preconditions | Execution Method | Required Role | Verification Query / Assertion | Rollback Procedure | Status |
|---:|---|---|---|---|---|---|---|
| 1 | `0001_initial_schema.sql` | Empty `public`, `pgcrypto` present | Dashboard SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `28` `public` tables, `12` indexes, `28` `updated_at` triggers, `set_updated_at()` | `ROLLBACK;` (pre-commit) or `DROP TABLE ... CASCADE` on fresh empty DB | **EXECUTABLE** |
| 2 | `0002_rls_policies.sql` | Step 1 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `28/28` RLS enabled, `5` helpers, `47` `public` policies | `ROLLBACK;` (pre-commit) or drop policies/helpers + disable RLS | **EXECUTABLE** |
| 3a | `0003` bucket (`learning-materials`, `public=false`) | Step 2 committed | **Dashboard → Storage → New Bucket** *(preferred)* or `INSERT` if `postgres` has grant | Dashboard UI / `postgres` *(verify)* | `SELECT id, public FROM storage.buckets WHERE id='learning-materials'` → `public=false` | Delete empty bucket in UI | **EXECUTABLE (via UI)** |
| 3b | `0003` `storage.objects` policies | Superseded — **skip** *(go straight to Steps 5b + 14b)* | Do NOT create broad `0003` policies | `supabase_storage_admin` | N/A (final policies set in Steps 5b & 14b) | N/A | **BLOCKED (skip safely)** |
| 4 | `0004_rls_hardening.sql` | Step 2 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `3` subject helpers, `57` policies total *(do NOT stop here — F-01 active until 14a!)* | `ROLLBACK;` (pre-commit) or restore `0002` policies | **EXECUTABLE** |
| 5a | `0005` FK only (`fk_users_auth_users`, lines `6–18`) | Step 1 committed, `REFERENCES` on `auth.users` verified | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `EXISTS` `pg_constraint` `fk_users_auth_users` on `public.users` | `ROLLBACK;` or `ALTER TABLE public.users DROP CONSTRAINT fk_users_auth_users;` | **EXECUTABLE** |
| 5b | `0005` Storage `SELECT` policy (lines `24–47`) | Steps 1, 2, 3a, 4, 14a committed *(references `learning_materials` & helpers)* | **Dashboard → Storage → Policies UI** or Supabase Support | Platform Storage channel | `pg_policies` shows `"Scoped users can read authorized learning materials"` (`SELECT`) | Drop policy via same channel | **BLOCKED (needs UI/Support)** |
| 6 | `0006_postgres_role_grants.sql` | Step 5a committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `authenticated` has `arwd` on `28` tables; `postgres` `pg_default_acl` updated | `ROLLBACK;` or `REVOKE` | **EXECUTABLE** |
| 7 | `0007_topic_doubts.sql` | Steps 1–6 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `topic_doubts` exists, RLS enabled, `6` policies, `1` trigger | `ROLLBACK;` or `DROP TABLE public.topic_doubts CASCADE;` | **EXECUTABLE** |
| 8 | `0008_ai_doubt_sessions.sql` | Steps 1–6 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `ai_doubt_sessions` & `ai_doubt_messages`, RLS enabled, `4` policies | `ROLLBACK;` or `DROP TABLE ... CASCADE;` | **EXECUTABLE** |
| 9 | `0009_doubt_expiry_and_mark_read.sql` | Step 7 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `student_read_at` col, `guard_topic_doubts_student_update()` + trigger | `ROLLBACK;` or drop trigger/fn/col | **EXECUTABLE** |
| 10 | `0010_student_board_and_archive_support.sql` | Step 1 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `education_board`, `other_board_name`, `2` `CHECK`s, `3` idx | `ROLLBACK;` or drop constraints/idx/cols | **EXECUTABLE** |
| 11 | `0011_doubt_threads_escalation_and_soft_expiry.sql` | Steps 7, 9 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `topic_doubt_messages`, `7` cols, `5` policies, `2` `CHECK`s | `ROLLBACK;` or drop table/cols/constraints | **EXECUTABLE** |
| 12 | `0012_chapter_mastery_and_progression.sql` | Steps 1–6 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `test_attempt_questions`, `student_chapter_mastery`, `4` `CHECK`s, `2` policies | `ROLLBACK;` or drop tables/cols/constraints | **EXECUTABLE** |
| 13 | `0013_question_exposure_and_adaptive_revision.sql` | Steps 1–6, 12 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `student_question_exposure`, `exposure_recorded` col, `1` policy, `3` idx | `ROLLBACK;` or drop table/col/idx | **EXECUTABLE** |
| 14a | **`0014` Part A** (`public` lines `1–454`, `537–566`, `66` stmts) | Steps 1–13 committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `35/35` RLS, `69` `public` policies, `idx_learning_materials_storage_path`, `anon` `0/35` CRUD/`MAINTAIN`, F-01 fixed | `ROLLBACK;` (pre-commit) or restore snapshot | **EXECUTABLE** |
| 14b | **`0014` Part B** (`storage.objects` lines `456–535`, `4` stmts) | Steps 3a, 5b, **14a** committed | **Dashboard → Storage → Policies UI** or Supabase Support | Platform Storage channel | `storage.objects` shows `3` policies (`2` with `WITH CHECK`) | Drop/recreate via same channel | **BLOCKED (needs UI/Support)** |
| 15 | `0015_staff_and_curriculum_rls_hardening.sql` | **14a** committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `97` `public` policies, `is_current_teacher_profile(uuid)` exists | `ROLLBACK;` or restore `0002`/`0004` policies | **EXECUTABLE** |
| 16 | `0016_remaining_rls_hardening.sql` | **14a + 15** committed | SQL Editor / `psql` (`BEGIN; ... COMMIT;`) | `postgres` | `102` `public` policies, `14/14` custom fns `PUBLIC`/`anon` `EXECUTE=false`, `set_updated_at()` pinned `search_path=public` | `ROLLBACK;` or restore `0002`/`0004` policies | **EXECUTABLE** |

*(Note: After Step 16, capture your first baseline `pg_dump` + run read-only catalog verification + rehearse restore on disposable local PG17 before creating staging Auth users or running seeds.)*

---

## 8. Final Decision & Blocker Resolution Actions

**Decision: `READY WITH SPECIFIC BLOCKERS.`**

| Blocker | Exact Action Required to Resolve |
|---|---|
| **Storage policies (`0005` `SELECT`, `0014` Part B `INSERT`/`UPDATE`)** | After `public` Steps `1`–`16` commit, create the private `learning-materials` bucket (`public=false`) and test creating the `3` exact hardened policies via **Supabase Dashboard → Storage → Policies UI**. If rejected (e.g., `auth` schema `USAGE` or ownership error), open a **Supabase Support** request to apply them verbatim. |
| **Bucket creation (`0003` L5)** | Use **Dashboard → Storage → New bucket** (`learning-materials`, `public = false`), or verify `has_table_privilege('postgres', 'storage.buckets', 'INSERT')` first. |
| **Free-tier backup / PITR** | Install/confirm `pg_dump` locally and rehearse restoring a baseline logical dump into disposable local PG17 before loading real/test data. Plan plan upgrade before any production launch. |
| **Optional `supabase_migrations` tracking** | Keep manual offline deployment ledger for initial rollout; initialize `supabase/config.toml` + baseline `schema_migrations` separately afterward if CLI workflows are desired. |

---

## 9. Explicit Safety Confirmation

- **No hosted database connections opened:** Confirmed.
- **No hosted SQL executed and zero migrations applied:** Confirmed.
- **No local source, canonical migration (`0001`–`0016`), or `.env` files modified:** Confirmed.
- **No secrets, keys, tokens, or connection strings printed or requested:** Confirmed.
- **No Gemini API calls, Git operations, project resets, or deletions:** Confirmed.

Stopped after creating this execution plan. Do not begin deployment until explicitly approved.
