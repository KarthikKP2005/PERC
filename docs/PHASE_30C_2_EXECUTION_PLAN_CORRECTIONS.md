# PERC — Phase 30C.2: Migration Dependency and Execution Plan Correction

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICTLY READ-ONLY (zero hosted connections, zero SQL executed, zero source/migration/env edits)  
**Target:** Fresh Mumbai Supabase staging project `ytogxunxzpqofpdlwlbe` (PG `17.12`, Free tier)  
**Canonical Migrations `0001`–`0016`:** **UNCHANGED & UNAPPLIED**  
**Final Readiness Decision:** **READY WITH SPECIFIC BLOCKERS — STORAGE POLICY EXECUTION & BACKUP/TX VERIFICATION REQUIRED**

---

## 1. Exact Corrections to Phase 30C.1

| Area | Phase 30C.1 Statement | Phase 30C.2 Correction |
|---|---|---|
| **Step ordering (`0005` Storage vs `0014` Part A)** | Listed `5b` (`0005` `SELECT` policy) at position 5 even though its precondition required `14a`. | **Reordered strictly:** all `public` prerequisites through `0014` Part A run first → bucket (`0003` L5–7) → `0005` Part B (`SELECT`) → `0014` Part B (`INSERT`/`UPDATE`) → `0015` → `0016`. |
| **Dashboard Storage Policy UI feasibility** | Framed as `"Recommended"` without explicitly flagging unverified complex expressions. | **Downgraded to `UNVERIFIED / BLOCKED`:** UI supports custom `USING`/`WITH CHECK` fields, but acceptance of our exact multi-table `EXISTS` + `split_part` + `auth.uid()` + custom helper expressions (and absence of `auth` schema errors) is **not verified** on Mumbai. |
| **Backup granularity** | Grouped logical backups broadly. | **Explicitly separated into 5 distinct layers** (full logical, schema-only, data-only, Storage object metadata, and actual Storage file contents/bytes). |
| **SQL Editor transaction atomicity** | Treated Dashboard SQL Editor and `psql` together under `BEGIN; ... COMMIT;`. | **Distinguished clearly:** `psql -v ON_ERROR_STOP=1 --single-transaction` provides strict fail-fast atomicity; Dashboard SQL Editor honors PG `BEGIN`/`COMMIT`/`ROLLBACK` within a script but **does NOT guarantee `ON_ERROR_STOP=1` abort/auto-rollback behavior in every UI path**. |
| **`0005` policy idempotency** | Noted `0005` policy lacked `DROP IF EXISTS` for the new name. | Re-confirmed verbatim from lines `21–24`: `DROP POLICY IF EXISTS` targets only the *old* `0003` name (`"Authenticated users can read learning materials"`), **not** the new `0005` name (`"Scoped users can read authorized learning materials"`) — so `0005` Part B is **single-shot**. |

---

## 2. Verified Migration Dependencies (`0003`, `0005`, `0014`)

Verified line-by-line against canonical unmodified files:

### Exact Policy Names & `DROP`/`CREATE` Statements

| File & Lines | Command | Exact Policy Name | Preceding `DROP POLICY IF EXISTS`? |
|---|---|---|---|
| `0003` L5–7 | `INSERT` | *(bucket `'learning-materials'`, `public = FALSE`)* | `ON CONFLICT (id) DO NOTHING` |
| `0003` L9–11 | `SELECT` | `"Authenticated users can read learning materials"` | No |
| `0003` L13–18 | `INSERT` | `"Admins and Teachers can upload learning materials"` | No |
| `0003` L20–25 | `UPDATE` | `"Admins and Teachers can update learning materials"` | No |
| `0005` L6–18 | `ALTER TABLE` | *(FK `fk_users_auth_users` on `public.users` → `auth.users(id)`)* | `DO $$ IF NOT EXISTS` guard |
| `0005` L21 | `DROP` | `"Authenticated users can read learning materials"` *(old `0003` name)* | **Yes (`IF EXISTS`)** |
| `0005` L23–47 | `SELECT` | `"Scoped users can read authorized learning materials"` *(new name)* | **No** *(single-shot)* |
| `0014` L453–454 | `CREATE INDEX` | `idx_learning_materials_storage_path` *(Part A)* | `IF NOT EXISTS` |
| `0014` L456–473 | `INSERT` | `"Admins and Teachers can upload learning materials"` *(Part B)* | **Yes (`IF EXISTS`)** |
| `0014` L475–535 | `UPDATE` | `"Admins and Teachers can update learning materials"` *(Part B)* | **Yes (`IF EXISTS`)** |

### Explicit Dependency Answers

1. **Does `0005` use `DROP POLICY IF EXISTS` for the original `0003` `SELECT` policy?**  
   **YES** — `0005` line `21` executes `DROP POLICY IF EXISTS "Authenticated users can read learning materials" ON storage.objects;`.
2. **If all three `0003` Storage policies are skipped, can `0005`'s Storage section execute successfully?**  
   **YES** (assuming an authorized Storage-owner channel + `public` tables/helpers exist). Line `21` is a safe no-op via `IF EXISTS`, and lines `23–47` create `"Scoped users can read authorized learning materials"` cleanly.
3. **Does `0005` require any policy or object created by `0003` other than the bucket?**  
   **NO** for DDL execution. Functionally, the `SELECT` policy filters `bucket_id = 'learning-materials'`, so the bucket must exist to serve files. It **does** depend on `public.learning_materials`, `public.chapters`, `public.is_admin()`, `public.current_app_role()`, `public.is_teacher_assigned_to_subject()`, `public.is_student_enrolled_in_subject()`, and `public.is_parent_linked_to_subject()` (from `0001`, `0002`, `0004`, and hardened by `0014` Part A).
4. **Does `0014` Part B safely replace or create policies when `0003` and `0005` policies were not installed?**  
   **YES** — lines `456` and `475` both begin with `DROP POLICY IF EXISTS`, so they are safe no-ops when absent and then create the final hardened `INSERT` and `UPDATE` policies. *(Part B still requires `public.chapters`, `public.learning_materials`, `auth.uid()`, and `0014` Part A's helpers + `idx_learning_materials_storage_path`.)*
5. **Are there duplicate policy names or conflicting policy definitions?**  
   **NO** when skipping `0003`'s `3` policies. The final `storage.objects` policy set has `3` unique, non-overlapping command names:
   - `SELECT`: `"Scoped users can read authorized learning materials"` (`0005` L23–47)
   - `INSERT`: `"Admins and Teachers can upload learning materials"` (`0014` Part B L456–473)
   - `UPDATE`: `"Admins and Teachers can update learning materials"` (`0014` Part B L475–535)

---

## 3. Corrected Ordered Deployment Sequence *(Strict Dependency Order — Do NOT Temporarily Install Broad `0003` Policies)*

| Order | Step / Split Range (Canonical Files Untouched) | Schema / Target | Required Role | Executable Today? |
|---:|---|---|---|---|
| 1 | `0001_initial_schema.sql` (full, L1–439) | `public` | `postgres` | **YES** *(single-shot)* |
| 2 | `0002_rls_policies.sql` (full, L1–308) | `public` | `postgres` | **YES** *(single-shot)* |
| 3 | `0004_rls_hardening.sql` (full, L1–207) | `public` | `postgres` | **YES** *(single-shot; F-01 active until Step 13)* |
| 4 | **`0005` Part A** (L6–18: `fk_users_auth_users` FK only) | `public.users` → `auth.users` | `postgres` | **YES** *(verified `REFERENCES` on `auth.users`)* |
| 5 | `0006_postgres_role_grants.sql` (full, L1–18) | `public` | `postgres` | **YES** *(idempotent)* |
| 6 | `0007_topic_doubts.sql` (full, L1–61) | `public` | `postgres` | **YES** *(idempotent)* |
| 7 | `0008_ai_doubt_sessions.sql` (full, L1–81) | `public` | `postgres` | **YES** *(idempotent)* |
| 8 | `0009_doubt_expiry_and_mark_read.sql` (full, L1–48) | `public` | `postgres` | **YES** *(idempotent)* |
| 9 | `0010_student_board_and_archive_support.sql` (full, L1–58) | `public` | `postgres` | **YES** *(single-shot: 2 unguarded `CHECK`s)* |
| 10 | `0011_doubt_threads_escalation_and_soft_expiry.sql` (full, L1–173) | `public` | `postgres` | **YES** *(idempotent)* |
| 11 | `0012_chapter_mastery_and_progression.sql` (full, L1–190) | `public` | `postgres` | **YES** *(idempotent)* |
| 12 | `0013_question_exposure_and_adaptive_revision.sql` (full, L1–67) | `public` | `postgres` | **YES** *(idempotent)* |
| 13 | **`0014` Part A** (L1–454 + L537–566; `66` stmts, incl. `idx_learning_materials_storage_path` & §7) | `public` | `postgres` | **YES** *(idempotent; fixes F-01 & `MAINTAIN`)* |
| 14 | **`0003` Part A** (L5–7: private bucket `learning-materials`, `public = false` — **skip L9–25**) | `storage.buckets` | Dashboard UI *(or verify `postgres` `INSERT`)* | **YES (via UI)** |
| 15 | **`0005` Part B** (L21–47: `SELECT` policy on `storage.objects`) | `storage.objects` | Platform Storage channel | **`BLOCKED`** *(see §4)* |
| 16 | **`0014` Part B** (L456–535: `INSERT` + `UPDATE` policies on `storage.objects`) | `storage.objects` | Platform Storage channel | **`BLOCKED`** *(see §4)* |
| 17 | `0015_staff_and_curriculum_rls_hardening.sql` (full, L1–724) | `public` | `postgres` | **YES** *(requires Step 13; ordered after Step 16)* |
| 18 | `0016_remaining_rls_hardening.sql` (full, L1–427) | `public` | `postgres` | **YES** *(requires Steps 13 & 17)* |

*Note: Canonical `0003`, `0005`, and `0014` remain untouched. Splitting is performed only at execution time using the exact line ranges above. `0015` and `0016` technically depend only on `0014` Part A in SQL (`to_regprocedure` guards), so ordering `17`–`18` after `16` preserves strict `0014 → 0015 → 0016` progression.*

---

## 4. Dashboard Storage Policy UI Feasibility & Storage Decision

**Storage Policy Execution Status: `BLOCKED` (unverified until tested via an authorized channel on Mumbai).**

| Expression Element Used in `0005` L23–47 & `0014` Part B L456–535 | Dashboard UI Field Support (Documented) | Verified on Mumbai (`ytogxunxzpqofpdlwlbe`)? |
|---|---|---|
| `auth.uid()` | Supported inside `USING` / `WITH CHECK` | **UNVERIFIED** *(depends on `auth` schema `USAGE` of UI's execution role)* |
| `public.current_app_role()`, `public.is_admin()`, `public.is_teacher_assigned_to_subject()` | Custom SQL functions allowed in expression boxes | **UNVERIFIED** |
| `EXISTS (...)` multi-table subqueries (`learning_materials` JOIN `chapters`) | Supported in custom policy expressions | **UNVERIFIED** |
| `split_part(storage.objects.name, '/', 1)` | Standard PG text expression *(Supabase docs often show `storage.foldername(name)[1]`, functionally similar)* | **UNVERIFIED** |
| Separate `USING` + `WITH CHECK` (`UPDATE` policy) | UI exposes separate `USING` and `WITH CHECK` boxes | **UNVERIFIED** *(confirm UI saves both clauses intact)* |
| Target roles (`authenticated` vs `PUBLIC`) | UI defaults/offers role picker (`authenticated` is strictly safer than omitted `TO` / `PUBLIC` since it also excludes `anon` at role level — note exact intentional difference if chosen!) | **UNVERIFIED** |

**Supported alternatives to investigate (no privilege bypasses):**
1. **First check (during authorized deployment window):** Attempt creating the `3` final policies in **Supabase Dashboard → Storage → Policies UI** for bucket `learning-materials`, then verify compiled `pg_policies` rows (`qual` and `with_check`). *(Remember: Supabase Storage executes an implicit `SELECT` check on upload `RETURNING`, so the `0005` `SELECT` policy must accompany `0014` Part B's `INSERT`/`UPDATE` policies.)*
2. **If UI rejects any expression or hits `permission denied for schema auth` / `must be owner of relation objects`:** Open a **Supabase Support** request to apply the exact `0005` Part B and `0014` Part B SQL statements through the platform's authorized Storage-owner channel.

---

## 5. Corrected Backup & Restore Plan (5 Distinct Layers, Free Tier)

| Layer | What It Contains | Included in `pg_dump`? | Required to Reconstruct PERC Staging? | Backup Mechanism |
|---|---|---|---|---|
| **1. Full logical backup** | `public` schema DDL + all `public` table rows (`-Fc` custom archive) | **Yes** (`--schema=public`) | **Yes** *(core app DB)* | Manual offline `pg_dump -Fc --schema=public` stored encrypted outside Git |
| **2. Schema-only backup** | `public` DDL + exported catalog SQL (`pg_policies`, `pg_proc`, `pg_trigger`, `pg_default_acl`, `relacl`) | **Yes** (`public` DDL); **manual SQL** for `storage` policies & ACL snapshots | **Yes** *(disaster/drift comparison)* | `pg_dump --schema-only --schema=public` + read-only catalog export |
| **3. Data-only backup** | Row contents of `public` tables only | **Yes** (`--data-only --schema=public`) | Needed only for data reload (no users/data yet on fresh staging) | `pg_dump --data-only --schema=public` |
| **4. Storage object metadata** | Rows in `storage.buckets` and `storage.objects` (paths, bucket IDs, owners, MIME metadata) | **Only if `--schema=storage` queried** *(export read-only as JSON/CSV; do NOT overwrite platform-managed `storage` schema during restore)* | **Metadata only** — **NOT sufficient to restore files!** | Read-only SQL export of `storage.buckets` + `storage.objects` |
| **5. Actual Storage file contents (bytes)** | Binary PDFs/images/attachments in Supabase Storage object store | **NO — NEVER in `pg_dump`!** | **Yes** once real/test files are uploaded *(currently `0` files on fresh staging)* | Separate Storage download/sync script using authorized backend Storage API credentials outside Git |

*(Zero database passwords, connection strings, or API keys are requested or displayed here. Supply credentials strictly via local secure shell prompts or secret manager during execution.)*

### Disposable Local PostgreSQL 17 Restore Rehearsal Plan
1. Create a fresh local PG17 database (`perc_restore_rehearsal`) with minimal Supabase-compatible `auth` / `storage` stubs and roles (`anon`, `authenticated`, `service_role`).
2. Restore the offline `pg_dump` archive via `pg_restore --no-owner --no-privileges` (or schema-only + data-only separately) **with `ON_ERROR_STOP=1`**.
3. Verify restored invariants: `35` `public` tables, `35/35` RLS enabled, `102` `public` policies, `14` custom functions (`PUBLIC`/`anon` `EXECUTE = false`), `idx_learning_materials_storage_path` present, expected row counts match source.
4. Document rehearsal result (date, archive SHA-256, restore exit code, verified counts), then drop the temporary database and stop the local PG17 cluster.

*(Point-in-Time Recovery / PITR is **NOT available** on Supabase Free tier and must be added before hosting real production student data.)*

---

## 6. Transaction & SQL Editor Safety Comparison

| Execution Mechanism | Multi-Statement Transactions (`BEGIN`/`COMMIT`/`ROLLBACK`) | Stop-on-First-Error Guarantee | Atomicity Assessment |
|---|---|---|---|
| **PostgreSQL 17 Engine** | Supports transactional DDL across **all** `16` PERC migrations (zero `CREATE INDEX CONCURRENTLY`, zero `VACUUM`). | Aborts current transaction on runtime error (`commands ignored until end of transaction block`). | **Full atomicity** when inside `BEGIN; ... COMMIT;`. |
| **Supabase Dashboard SQL Editor** | Runs pasted script on a session and honors explicit `BEGIN;` / `COMMIT;` / `ROLLBACK;`. | **Not guaranteed equivalent to `ON_ERROR_STOP=1` in every UI error path** — must NOT assume automatic `ROLLBACK;` on failure. | **Use with caution**; verify status after every run and issue explicit `ROLLBACK;` if an error occurs. |
| **`psql -v ON_ERROR_STOP=1 --single-transaction`** | Wraps full file in one explicit transaction automatically. | **Strictly stops on first SQL error** and returns non-zero exit code. | **STRONGLY PREFERRED** for all `postgres`-executable `public` steps (`1`–`13`, `17`–`18`). |

---

## 7. Remaining Blockers & Final Readiness Decision

| Blocker | Status | Required Action |
|---|---|---|
| Storage policy deployment (`0005` Part B `SELECT`, `0014` Part B `INSERT`/`UPDATE`) | **`BLOCKED`** | Test Dashboard → Storage → Policies UI on fresh Mumbai (after Step 14) or engage Supabase Support; verify compiled `pg_policies.qual` + `with_check`. |
| Bucket creation (`0003` Part A, `public=false`) | **Verify / UI ready** | Create via Dashboard → Storage → New bucket (`public = false`). |
| Free-tier backup tooling & local PG17 restore rehearsal | **Precondition** | Confirm offline `pg_dump`/`pg_restore` workflow (plus separate file-bytes backup once uploads begin). |
| Separate Mumbai `.env` configuration | **Precondition** | Keep `ldxswkcqmxomyifqnwyl` untouched; create dedicated staging env values only when authorized for smoke testing. |

### Final Readiness Decision
**`READY WITH SPECIFIC BLOCKERS — STORAGE POLICY EXECUTION & BACKUP/TX VERIFICATION REQUIRED`**

- All `public`-schema steps (`0001`, `0002`, `0004`, `0005` Part A, `0006`–`0013`, `0014` Part A, `0015`, `0016`) have verified dependency ordering and exact line-range splits (canonical files untouched), and are best executed via `psql -v ON_ERROR_STOP=1 --single-transaction`.
- Steps `15`–`16` (`0005` Part B, `0014` Part B on `storage.objects`) remain **`BLOCKED`** pending verification of the Dashboard Storage Policies UI or Supabase Support.

---

## 8. Explicit Safety Confirmation

- **No hosted database connections or SQL executed:** Confirmed.
- **No migrations applied (`0001`–`0016` untouched):** Confirmed.
- **No local source, canonical migration, or `.env` files modified:** Confirmed.
- **No Git operations, Gemini API calls, project resets, or deletions:** Confirmed.
- **No secrets, passwords, API keys, or connection strings displayed or requested:** Confirmed.

Stopped after producing this report.
