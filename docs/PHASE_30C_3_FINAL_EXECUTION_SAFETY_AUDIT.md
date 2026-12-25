# PERC — Phase 30C.3: Final Backup, Migration-Split & Execution Safety Audit

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Target:** Mumbai Supabase staging project `ytogxunxzpqofpdlwlbe` (PG `17.12`, Free tier)  
**Mode:** STRICTLY READ-ONLY (zero hosted connections, zero databases created/restored/deleted, zero source/migration/env edits)  
**Canonical Migrations `0001`–`0016`:** **UNCHANGED & UNAPPLIED**  
**Final Readiness Decision:** **READY WITH SPECIFIC BLOCKERS**

---

## 1. Key Findings & Critical Correction Caught

1. **Bug Caught in Phase 30C.1 / 30C.2 (`0005` Part B Line Range):** Character-level lexer verification (`audit_30c3_rigorous.py`) proved that citing `0005` Part B as `lines 21–47` **truncated line `48` (`);`)**, leaving an unbalanced parenthesis (`paren_depth = 1`) and missing trailing semicolon. **Corrected exact range:** **`0005` Part B = lines `21–48`**.
2. **`0014` Split Verified 100% Exact:** Concatenating `0014` Part A (`lines 1–454` + `lines 537–566`) yields `66` complete statements, `9` balanced dollar blocks, `0` `storage.` references, and zero dependencies on Part B (`lines 456–535`, `4` complete statements). `66 + 4 = 70` canonical statements; normalized token equality = **`True`**; overlaps = `[]`; uncovered non-comment lines = `[]`.
3. **All `15/15` Public-Schema `psql` Execution Units Verified Transaction-Safe:** `ALL_PUBLIC_UNITS_PSQL_SAFE = True` — zero embedded transaction controls (`BEGIN`/`COMMIT`/`ROLLBACK`), zero `CONCURRENTLY`/`VACUUM`/non-transactional DDL, zero `psql` meta-commands, all quotes/parens/dollar blocks balanced, and every unit terminates with `;`.
4. **Public-schema `pg_dump` is NOT a complete Supabase project backup:** Auth users, Storage object metadata, uploaded Storage file bytes, platform roles/extensions, and Dashboard project config are **outside** `--schema=public` (§2).

---

## 2. Complete Supabase Recovery Scope

> **Explicit disclaimer:** `pg_dump --schema=public` captures **only** PERC's application schema and data. It is **not** a complete Supabase project backup.

| Component | Captured by `pg_dump --schema=public`? | Exportable via Authorized, Supported Method? | Restorable Independently? | Free-Tier Limitations |
|---|---|---|---|---|
| **1. PERC `public` schema & table data** | **Yes** (`-Fc`, `--schema-only`, or `--data-only`) | Yes (`pg_dump` via authorized DB session) | Yes (to empty `public` schema, preserving `auth.users` FK order if `0005` applied) | No automated daily backups / no PITR; manual offline dumps only |
| **2. Supabase Auth users & identity records** (`auth.users`, `auth.identities`, sessions, MFA, refresh tokens) | **NO** | Partially — Admin Auth API / SQL read of `auth.users` & `auth.identities` (never expose password hashes/secrets in repo/logs) | **Limited** — recreating users via Auth API generates new UUIDs unless preserved via Supabase-supported migration/import; **invalidates active sessions** | No managed Auth backup/PITR on Free tier |
| **3. Storage bucket & object metadata** (`storage.buckets`, `storage.objects`) | **NO** | Yes — read-only SQL/JSON export of `storage.buckets` + `storage.objects` rows *(and `pg_policies` for `storage`)* | **Metadata only** — **do NOT overwrite** platform-managed `storage` schema tables during restore; recreate buckets + policies cleanly via authorized channel | Same Free-tier lack of automated backups |
| **4. Actual uploaded Storage file bytes** (PDFs, images, attachments) | **NO — NEVER in `pg_dump`** | Yes — separate authorized backend/Storage API download sync into encrypted offline storage | Yes — re-upload bytes to matching `{chapter_id}/...` paths & verify DB `learning_materials.storage_path` parity | Not backed up by Supabase Free; must back up independently once files exist |
| **5. Roles, grants, extensions, DB config** (`pg_roles`, `pg_default_acl`, `pg_extension`, `pg_proc`, `pg_policies`, `storage` ownership) | **Partially** (`public` objects/grants only; **NOT** cluster roles, `supabase_admin` defaults, or `storage` policies) | Yes — read-only catalog SQL snapshots (`pg_policies`, `pg_proc`, `pg_default_acl`, `pg_extension`, `pg_auth_members`) | Platform roles/extensions are provisioned by Supabase, not restored via `pg_dumpall`; custom policies/grants replay via migrations | `supabase_admin`-owned defaults & `storage.objects` ownership remain outside `postgres` control |
| **6. Project-level Dashboard configuration** (Auth providers, redirect URLs, SMTP, JWT/API keys, CORS/bucket limits, webhooks/cron, `.env` files) | **NO** | Manual documented inventory + encrypted secret manager outside Git *(never commit or print secrets)* | Manual reconfiguration in Supabase Dashboard & deployment platform | No automated Infrastructure-as-Code backup built into Free tier |

### Practical Recovery Plans

- **Plan A — Current Empty Staging Project (`ytogxunxzpqofpdlwlbe`, zero real users/files):**
  1. Rely on `psql -v ON_ERROR_STOP=1 --single-transaction` for atomic rollback of any failed migration step.
  2. After schema rollout (`0001`–`0016` + Storage policies), capture a baseline `pg_dump --schema-only --schema=public` + read-only catalog JSON snapshot (`pg_policies`, `pg_proc`, `pg_default_acl`, `pg_extension`, `storage.buckets`).
  3. While staging holds zero real data, severe post-commit drift can be corrected via targeted rollback SQL or rebuilding the empty staging schema.
- **Plan B — Future Environment With Real Student Data & Uploaded Files:**
  1. **Upgrade off Supabase Free** to a plan with **automated daily backups and PITR** *before* onboarding real students.
  2. Supplement managed backups with scheduled offline `pg_dump -Fc --schema=public`, Auth identity export plan, Storage metadata snapshot, **and** separate encrypted object-storage byte sync.
  3. Test end-to-end restoration (DB + file bytes + Auth mapping verification) regularly in an isolated non-production environment.

---

## 3. Rigorous Migration-Split Boundary Verification (`audit_30c3_rigorous.py`)

Verified via character-level SQL lexer scanning comments (`--`, `/* */`), single-quoted strings (`'...'`), dollar-quoted blocks (`$tag$...$tag$`), parentheses, trailing `;`, and `storage.` references. **No canonical migration file was edited.**

### 3.1 `0014_security_and_rls_hardening.sql` (`566` lines, `70` stmts, `9` `$blocks`, SHA-256 `6C5C96F4B3D5E2D3...`)

| Slice | Line Range | Stmts | `$blocks` | Paren Depth | Ends with `;`? | `storage.` Ref? | First / Last Code Line | Status |
|---|---|---:|---:|---:|---:|---:|---|---|
| **Part A (head)** | **`1–454`** | `41` | `9` | `0` | **Yes** | **No** | `L8: CREATE OR REPLACE FUNCTION public.is_student_owner...` / `L454: ON public.learning_materials(storage_path);` | **PASS** |
| **Part B (Storage)** | **`456–535`** | `4` | `0` | `0` | **Yes** | **Yes** | `L456: DROP POLICY IF EXISTS "Admins and Teachers can upload...` / `L535: );` | **PASS** |
| **Part A (tail)** | **`537–566`** | `25` | `0` | `0` | **Yes** | **No** | `L538: REVOKE INSERT, UPDATE, DELETE, TRUNCATE...` / `L566: GRANT SELECT, INSERT ON public.topic_doubt_messages TO authenticated;` | **PASS** |
| **Part A concat** | **`1–454` + `537–566`** | **`66`** | **`9`** | **`0`** | **Yes** | **No** | Complete, self-contained `public`-only script | **PASS** |

- **Parity & integrity:** `66 + 4 = 70 == canonical 70` (**PASS**); `UNCOVERED_NON_COMMENT_LINES = []` (`L455` and `L536` are blank); `NORM_EXACT_MATCH = True`; `OVERLAPS = []`.
- **Dependency check:** Part A tail (`L537–566`) contains **zero** `storage.` references and zero dependencies on Part B policies.

### 3.2 `0005_storage_and_user_fk_hardening.sql` (`48` lines, `3` stmts, `1` `$block`, SHA-256 `9CB631CF2BD12AC0...`)

| Slice | Line Range | Stmts | `$blocks` | Paren Depth | Ends with `;`? | `storage.` Ref? | First / Last Code Line | Status |
|---|---|---:|---:|---:|---:|---:|---|---|
| **Part A (FK)** | **`6–18`** | `1` | `1` | `0` | **Yes** | **No** | `L6: DO $$` / `L18: END $$;` | **PASS** |
| ~~Part B (old 30C.1/2)~~ | ~~`21–47`~~ | `2` | `0` | **`1`** | **NO** | Yes | *Truncated closing `);` at line `48`!* | **FAIL (FIXED)** |
| **Part B (corrected)** | **`21–48`** | **`2`** | **`0`** | **`0`** | **Yes** | **Yes** | `L21: DROP POLICY IF EXISTS "Authenticated users can read...` / `L48: );` | **PASS** |

- **Corrected parity & integrity:** `1 + 2 = 3 == canonical 3` (**PASS**); `UNCOVERED_NON_COMMENT_LINES = []`; `NORM_EXACT_MATCH = True`; `OVERLAPS = []`.

### 3.3 `0003_storage_buckets.sql` (`25` lines, `4` stmts, `0` `$blocks`, SHA-256 `7772E99F3C1403A0...`)

| Slice | Line Range | Stmts | `$blocks` | Paren Depth | Ends with `;`? | `storage.` Ref? | First / Last Code Line | Status |
|---|---|---:|---:|---:|---:|---:|---|---|
| **Bucket only** | **`5–7`** | `1` | `0` | `0` | **Yes** | Yes | `L5: INSERT INTO storage.buckets...` / `L7: ON CONFLICT (id) DO NOTHING;` | **PASS** |
| **Skipped broad policies** | **`9–25`** | `3` | `0` | `0` | **Yes** | Yes | `L9: CREATE POLICY "Authenticated users...` / `L25: );` | **PASS** |

- **Parity & integrity:** `1 + 3 = 4 == canonical 4` (**PASS**); `UNCOVERED_NON_COMMENT_LINES = []`; `NORM_EXACT_MATCH = True`; `OVERLAPS = []`.

---

## 4. `psql` Execution Safety Audit (All `15` Public-Schema Units)

| Execution Unit | OK? | Stmts | `$blocks` | Embedded `BEGIN`/`COMMIT`/`ROLLBACK` | Non-Tx DDL | `psql` Meta-Cmds |
|---|---|---:|---:|---|---|---|
| `0001_initial_schema.sql` | **True** | `43` | `2` | `[]` | `[]` | `[]` |
| `0002_rls_policies.sql` | **True** | `80` | `5` | `[]` | `[]` | `[]` |
| `0004_rls_hardening.sql` | **True** | `21` | `3` | `[]` | `[]` | `[]` |
| `0005` Part A (`L6–18`) | **True** | `1` | `1` | `[]` | `[]` | `[]` |
| `0006_postgres_role_grants.sql` | **True** | `7` | `0` | `[]` | `[]` | `[]` |
| `0007_topic_doubts.sql` | **True** | `21` | `0` | `[]` | `[]` | `[]` |
| `0008_ai_doubt_sessions.sql` | **True** | `20` | `0` | `[]` | `[]` | `[]` |
| `0009_doubt_expiry_and_mark_read.sql` | **True** | `7` | `1` | `[]` | `[]` | `[]` |
| `0010_student_board_and_archive_support.sql` | **True** | `11` | `0` | `[]` | `[]` | `[]` |
| `0011_doubt_threads_escalation_and_soft_expiry.sql` | **True** | `28` | `2` | `[]` | `[]` | `[]` |
| `0012_chapter_mastery_and_progression.sql` | **True** | `32` | `2` | `[]` | `[]` | `[]` |
| `0013_question_exposure_and_adaptive_revision.sql` | **True** | `14` | `0` | `[]` | `[]` | `[]` |
| `0014` Part A (`L1–454` + `L537–566`) | **True** | `66` | `9` | `[]` | `[]` | `[]` |
| `0015_staff_and_curriculum_rls_hardening.sql` | **True** | `90` | `2` | `[]` | `[]` | `[]` |
| `0016_remaining_rls_hardening.sql` | **True** | `64` | `3` | `[]` | `[]` | `[]` |

### Exact Recommended `psql` Command Pattern *(Zero Credentials / Connection Strings Shown)*

```text
psql -v ON_ERROR_STOP=1 --single-transaction -f <path_to_sql_unit>
```

*(Supply target host/port/db/role securely via local `PGHOST`/`PGPORT`/`PGDATABASE`/`PGUSER` or `.pgpass` / secret manager — never pass passwords inline on command lines or commit them.)*

- **How failure is detected:** `psql` immediately halts on the first SQL error, issues `ROLLBACK` for the single transaction, prints `ERROR:` to stderr, and exits with a **non-zero exit code** (`3` for SQL errors).
- **How to verify zero partial migration committed:** Run a read-only check comparing `count(*)` from `pg_tables` (`schemaname='public'`), `pg_policies` (`schemaname='public'`), `pg_proc` (`pronamespace='public'::regnamespace`), and `pg_constraint` against the exact pre-step baseline counts recorded before the failed step.

---

## 5. Local PG17 Restore Rehearsal Scope *(No DB Created/Restored in This Audit)*

| Rehearsal Category | What Disposable Local PG17 **Proves** | What It **Cannot Prove** About Hosted Supabase |
|---|---|---|
| **1. PERC `public` schema restore** | `pg_dump`/`pg_restore` archive integrity, DDL replay order, `35` tables, `35/35` RLS, `102` policies, `14` custom functions, row counts, constraint checks | Hosted connection pooler latency, Supabase extension versions/schemas, or `supabase_admin` ownership quirks |
| **2. Auth dependency & identity limits** | FK compatibility against a stubbed `auth.users(id)` table | Hosted Supabase GoTrue Auth API behavior, JWT signing/JWKS, active sessions, MFA/OAuth identities, or password-hash portability |
| **3. Storage metadata reconstruction** | SQL policy syntax/RLS evaluation against stubbed `storage.buckets` + `storage.objects` | Hosted `supabase_storage_admin` ownership, Dashboard UI expression acceptance, or `auth` schema `USAGE` grants |
| **4. Storage file-byte recovery** | N/A *(local PG17 does not store S3 object bytes)* | Supabase Storage S3 bucket availability, signed URL issuance/expiry, or actual PDF/image byte checksum parity |

---

## 6. Final Dependency-Ordered Deployment Checklist *(DO NOT EXECUTE WITHOUT APPROVAL)*

- [ ] **Staging isolation:** Confirm target ref is strictly `ytogxunxzpqofpdlwlbe` (Mumbai) — verify `ldxswkcqmxomyifqnwyl` and `inflndryszjyyqndbfiy` are untouched; keep separate staging env configs outside Git.
- [ ] **Backup prerequisite:** Confirm Free-tier limitation acknowledged; confirm `pg_dump` / `pg_restore` tooling ready for post-schema baseline capture and local PG17 restore rehearsal.
- [ ] **Public migrations (`psql -v ON_ERROR_STOP=1 --single-transaction -f <unit>` as `postgres`):**
  1. `0001_initial_schema.sql` (`43` stmts)
  2. `0002_rls_policies.sql` (`80` stmts)
  3. `0004_rls_hardening.sql` (`21` stmts)
  4. `0005` Part A (`L6–18`, `1` stmt — `fk_users_auth_users`)
  5. `0006_postgres_role_grants.sql` (`7` stmts)
  6. `0007_topic_doubts.sql` (`21` stmts)
  7. `0008_ai_doubt_sessions.sql` (`20` stmts)
  8. `0009_doubt_expiry_and_mark_read.sql` (`7` stmts)
  9. `0010_student_board_and_archive_support.sql` (`11` stmts)
  10. `0011_doubt_threads_escalation_and_soft_expiry.sql` (`28` stmts)
  11. `0012_chapter_mastery_and_progression.sql` (`32` stmts)
  12. `0013_question_exposure_and_adaptive_revision.sql` (`14` stmts)
  13. `0014` Part A (`L1–454` + `L537–566`, `66` stmts — **fixes F-01 & `MAINTAIN`**)
- [ ] **Private bucket creation (`0003` Part A, `L5–7`):** Create `learning-materials` (`public = false`) once via Dashboard → Storage → New bucket *(skip `0003` L9–25 broad policies)*.
- [ ] **`[BLOCKED]` Storage policy installation — `0005` Part B (`L21–48`, `2` stmts, `SELECT`):** Install via verified authorized channel (Dashboard Storage Policies UI or Supabase Support).
- [ ] **`[BLOCKED]` Storage policy installation — `0014` Part B (`L456–535`, `4` stmts, `INSERT` + `UPDATE`):** Install via same verified authorized channel.
- [ ] **Verify `storage.objects` policies via `pg_policies`:** Confirm exactly `3` policies (`SELECT`, `INSERT`, `UPDATE`), `with_check IS NOT NULL` on both `INSERT` and `UPDATE`, and exact match with `0005` L23–48 & `0014` L456–535.
- [ ] **Public migrations (cont., as `postgres`):**
  14. `0015_staff_and_curriculum_rls_hardening.sql` (`90` stmts)
  15. `0016_remaining_rls_hardening.sql` (`64` stmts)
- [ ] **Post-migration read-only verification:** `35` `public` tables (`35/35` RLS), `102` `public` policies (`0` duplicate, `0` restrictive), `3` `storage.objects` policies (`2` `with_check`), `14/14` custom functions `PUBLIC`/`anon` `EXECUTE = false`, `idx_learning_materials_storage_path` present, `anon` `0/35` CRUD/`MAINTAIN`, `learning_materials.is_published = true` in `pg_policies.qual`.
- [ ] **Baseline offline backup + local PG17 restore rehearsal** before adding staging test Auth users or curriculum data.

---

## 7. Remaining Blockers & Final Readiness Decision

- **Remaining Blockers:**
  1. **Storage policy execution (`0005` Part B `L21–48`, `0014` Part B `L456–535`) — `BLOCKED`:** Unverified Dashboard Storage Policies UI expression acceptance / `auth` schema `USAGE` vs Supabase Support intervention.
  2. **Staging environment isolation / `.env` setup — Precondition:** Separate Mumbai staging env configs not yet created (local `.env` files still reference `ldxswkcqmxomyifqnwyl`).
  3. **Free-tier backup / PITR limitation — Accepted staging constraint:** Must upgrade before production student data.

### Final Readiness Decision
**`READY WITH SPECIFIC BLOCKERS`**

Every `public`-schema migration unit and split range (`0001`–`0016`, including corrected `0005` Part B **`L21–48`**) is now rigorously verified line-by-line and confirmed `psql --single-transaction` safe. Only the Storage policy execution channel (`0005` Part B & `0014` Part B) and pre-deployment staging preconditions remain open.

---

## 8. Explicit Safety Confirmation

- **No hosted Supabase connections or SQL execution:** Confirmed.
- **No migrations applied (`0001`–`0016` untouched):** Confirmed.
- **No databases created, restored, or deleted:** Confirmed.
- **No source, migration, or `.env` files modified:** Confirmed.
- **No Git operations, Gemini API calls, resets, or destructive operations:** Confirmed.
- **No secrets, passwords, API keys, or connection strings requested, displayed, or exposed:** Confirmed.

Stopped after producing this report. Do not begin deployment without explicit approval.
