# PERC — Phase 30C.4: Final Pre-Deployment Readiness & Storage Execution Channel Resolution

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Target Staging Project:** `ytogxunxzpqofpdlwlbe` (Mumbai `ap-south-1`, PostgreSQL `17.12`, Free tier)  
**Mode:** STRICTLY READ-ONLY — PRE-DEPLOYMENT AUDIT ONLY  
**Canonical Migrations `0001`–`0016`:** **UNCHANGED & UNAPPLIED**  
**Final Readiness Decision:** **READY WITH SPECIFIC BLOCKERS**

---

## 1. Executive Summary

PERC is technically ready for controlled **public-schema** deployment to the fresh Mumbai staging project `ytogxunxzpqofpdlwlbe`, with **local PostgreSQL `17.10` tooling verified on `PATH`**, **zero stray scripts or CLI links pointing to `ldxswkcqmxomyifqnwyl` or `inflndryszjyyqndbfiy`**, and **all `15` public execution units rigorously verified line-by-line**.

**Important Storage Discovery (Official Docs vs Unverified Live Behavior):**
- Official Supabase documentation states that hosted Supabase ships **`supautils`**, which allows the `postgres` role to execute **`CREATE POLICY` / `DROP POLICY` on `storage.objects`** even though `storage.objects` is owned by `supabase_storage_admin`. The `42501: must be owner of table objects` error typically comes from `ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;` (which **neither** `0005` Part B `L21–48` **nor** `0014` Part B `L456–535` contains!).
- Plain local PG17 lacked `supautils`, which explains why our local non-owner simulation failed in Phases 29E/30B.
- **However, per strict read-only discipline, this capability has NOT yet been verified live on Mumbai `ytogxunxzpqofpdlwlbe`.** Therefore, Storage policy deployment remains a live-verification blocker until tested during an approved deployment window.

---

## 2. Storage Execution Channel Investigation (`0005` L21–48 & `0014` L456–535)

Confirmed from unmodified canonical files: **neither** `0005` Part B (`L21–48`) **nor** `0014` Part B (`L456–535`) contains `ALTER TABLE storage.objects ...`. Both contain only `DROP POLICY IF EXISTS` and `CREATE POLICY` on `storage.objects` (RLS is already enabled on all `10/10` Storage tables on Mumbai).

### Method A — Supabase Dashboard → Storage → Policies UI

| Capability Required | Official Documentation Status | Verified on Mumbai? |
|---|---|---|
| Custom `USING` / `WITH CHECK` expressions | Documented (`Custom policy` editor) | **Unverified** |
| `auth.uid()` | Documented | **Unverified** |
| `public.current_app_role()`, `public.is_admin()`, `public.is_teacher_assigned_to_subject()` | Custom SQL expressions allowed *(no guarantee documented for every helper)* | **Unverified** |
| `EXISTS` subqueries & `learning_materials` JOIN `chapters` | Documented (`EXISTS` examples supported) | **Unverified** |
| `split_part(storage.objects.name, '/', 1)` | Standard PG text expression *(docs commonly show `storage.foldername(name)[1]`)* | **Unverified** |
| Separate `USING` and `WITH CHECK` for `UPDATE` | UI exposes separate fields | **Unverified** |
| Explicit target role (`authenticated`) | Documented (`authenticated` picker) | **Unverified** |

- **Classification:** **`POSSIBLE BUT UNVERIFIED`**

### Method B — Supabase SQL Editor / `psql` (`postgres` Role + `supautils`)

- **Documented mechanism:** Official Supabase documentation confirms `supautils` allows `postgres` to execute `CREATE POLICY` / `DROP POLICY` on `storage.objects` without owning the relation, provided no `ALTER TABLE storage.objects` statement is included.
- **Unverified assumptions on Mumbai:** Whether `supautils` is active on `ytogxunxzpqofpdlwlbe` **and** allows policy definitions referencing `auth.uid()`, `public.chapters`, and `public.learning_materials` without `42501` / `permission denied for schema auth` **cannot be proven without executing DDL** (not performed in this read-only phase).
- **Classification:** **`DOCUMENTED AND SUPPORTED`** *(platform mechanism)* / **`POSSIBLE BUT UNVERIFIED`** *(for our exact `0005` + `0014` Part B statements on `ytogxunxzpqofpdlwlbe` until executed in an approved window)*.

### Method C — Supabase Support *(Fallback Only)*

- **When to use:** Only if **both** SQL Editor/`psql` (`supautils`) **and** Dashboard → Storage → Policies UI reject `0005` Part B or `0014` Part B with `42501` / ownership / `auth` schema errors.
- **Non-secret details for support ticket:** Project ref `ytogxunxzpqofpdlwlbe` (`ap-south-1`), PostgreSQL `17.12`, exact SQL error + SQLSTATE, note that RLS is already enabled and no `ALTER TABLE` is executed, and the verbatim `0005` L21–48 & `0014` L456–535 `CREATE POLICY` SQL. *(Never include keys, passwords, JWTs, or connection strings.)*
- **Classification:** **`REQUIRES SUPABASE SUPPORT`** *(fallback only if Methods A and B fail on Mumbai)*.

---

## 3. Staging Environment Isolation Audit

### Verified Local Scan Results (`task-561`, non-doc repository files, zero secrets printed)

- **CLI links / automation configs:** `supabase/.temp` = `False`, `.supabase` = `False`, `supabase/config.toml` = `False`, `.github` = `False`.
- **Files referencing any known project ref:**

| File | Original (`ldxswkcqmxomyifqnwyl`) | Ireland (`inflndryszjyyqndbfiy`) | Mumbai (`ytogxunxzpqofpdlwlbe`) |
|---|---:|---:|---:|
| `apps\admin\.env` | **True** | False | False |
| `apps\backend\.env` | **True** | False | False |
| `apps\mobile\.env` | **True** | False | False |

- **All other source files, scripts, JSON/TOML/YAML/PS1/SH files:** **Zero** hardcoded project references.
- **Accidental execution risk against original project:** **LOW for scripts**, **HIGH if an operator runs backend/CLI blindly using default `.env`!**
- **Variables that must differ for Mumbai staging (names only):**
  - Backend: `APP_ENV` (`staging`), `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `SUPABASE_JWT_AUDIENCE`, `CORS_ORIGINS`.
  - Admin: `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.
  - Mobile: `EXPO_PUBLIC_API_BASE_URL`, `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`.
- **Safe future strategy (no overwriting existing `.env`):** Keep existing `.env` files untouched; store Mumbai staging credentials in separate gitignored `.env.staging` files (or inject strictly per-session env vars) and verify project ref `ytogxunxzpqofpdlwlbe` before every command. *(Not created in this phase.)*

---

## 4. Local PostgreSQL 17 & Shell Tooling Audit (`task-560`)

| Tool | Available? | Path / Version | Hosted `17.12` Compatibility |
|---|---|---|---|
| **PowerShell** | **Yes** | `5.1.26100.10248` | Ready |
| **`psql`** | **Yes (on `PATH`)** | `C:\Program Files\PostgreSQL\17\bin\psql.exe` — **`17.10`** | Major match (`17 == 17`); compatible |
| **`pg_dump`** | **Yes (on `PATH`)** | `C:\Program Files\PostgreSQL\17\bin\pg_dump.exe` — **`17.10`** | Major match (`17 == 17`); update to `>= 17.12` only if minor catalog mismatch occurs |
| **`pg_restore`** | **Yes (on `PATH`)** | `C:\Program Files\PostgreSQL\17\bin\pg_restore.exe` — **`17.10`** | Compatible with local `pg_dump 17.10` custom-format (`-Fc`) archives |
| **`pg_ctl` / `postgres`** | **Yes** | `C:\Program Files\PostgreSQL\17\bin\` — **`17.10`** | Ready for future disposable local restore rehearsal |
| **`supabase` CLI** | **No** | `NOT_ON_PATH` | Not required for `psql` SQL deployment |

- **Custom-format backup capability:** Local environment **can** run `pg_dump -Fc` and `pg_restore` against PG17 (no DB created/restored in this phase).

---

## 5. Backup & Restore Preparation Checklist

> **`pg_dump --schema=public` captures ONLY PERC's `public` tables, data, indexes, functions, triggers, and `public` RLS policies.** It does **NOT** capture `auth.*` users/sessions, `storage.buckets`/`storage.objects` metadata, S3 file bytes, cluster roles/`supabase_admin` defaults, or Dashboard project configuration.

- [ ] **1. Full PERC `public` logical backup:** `pg_dump -Fc --schema=public -f <offline_encrypted_archive>` *(credentials via `.pgpass` / prompt — never inline)*.
- [ ] **2. Schema-only backup:** `pg_dump --schema-only --schema=public` + catalog snapshots (`pg_policies`, `pg_proc`, `pg_trigger`, `pg_default_acl`, `pg_extension`).
- [ ] **3. Data-only backup:** `pg_dump --data-only --schema=public` *(meaningful once test/student data exists)*.
- [ ] **4. Read-only Storage metadata export:** SQL/JSON snapshot of `storage.buckets`, `storage.objects` rows, and `storage` `pg_policies`.
- [ ] **5. Separate actual Storage file-byte backup:** Authorized Storage API download sync stored encrypted outside Git *(required once real PDFs/images exist; currently `0` objects on fresh Mumbai)*.
- [ ] **6. Auth user & identity recovery limits documented:** `auth.users`/`auth.identities` require separate handling; recreating via Auth API changes UUIDs unless imported via supported path and resets active sessions.
- [ ] **7. Platform config & secret inventory:** Dashboard Auth settings, redirect URLs, SMTP, CORS/bucket limits, and `.env` values tracked securely outside Git.

*Free-tier reminder: No automated daily backups and no PITR. Upgrade before real student production data.*

---

## 6. Final Migration Execution Checklist (Phase 30C.3 Canonical Order)

### Exact Execution Units *(Unchanged Canonical Files)*

**Public-schema units (`psql -v ON_ERROR_STOP=1 --single-transaction -f <unit>` as `postgres`):**
1. `0001_initial_schema.sql` (`43` stmts)
2. `0002_rls_policies.sql` (`80` stmts)
3. `0004_rls_hardening.sql` (`21` stmts)
4. `0005` Part A — lines `6–18` (`1` stmt: `fk_users_auth_users`)
5. `0006_postgres_role_grants.sql` (`7` stmts)
6. `0007_topic_doubts.sql` (`21` stmts)
7. `0008_ai_doubt_sessions.sql` (`20` stmts)
8. `0009_doubt_expiry_and_mark_read.sql` (`7` stmts)
9. `0010_student_board_and_archive_support.sql` (`11` stmts)
10. `0011_doubt_threads_escalation_and_soft_expiry.sql` (`28` stmts)
11. `0012_chapter_mastery_and_progression.sql` (`32` stmts)
12. `0013_question_exposure_and_adaptive_revision.sql` (`14` stmts)
13. `0014` Part A — lines `1–454` + `537–566` (`66` stmts)
14. `0015_staff_and_curriculum_rls_hardening.sql` (`90` stmts)
15. `0016_remaining_rls_hardening.sql` (`64` stmts)

**Storage units *(after `0014` Part A, before `0015` to keep strict `0014 → 0015 → 0016`)*:**
- `0003` Part A — lines `5–7`: private bucket `learning-materials` (`public = false`) only *(skip L9–25)*.
- `0005` Part B — **lines `21–48`**: final `SELECT` policy (`2` stmts; **includes line `48` `);`**).
- `0014` Part B — lines `456–535`: final `INSERT` + `UPDATE` policies (`4` stmts).

### Pre-Execution Checks (Before Every Hosted Unit)
- [ ] Target project ref is strictly `ytogxunxzpqofpdlwlbe`.
- [ ] Active DB role (`postgres`) and PG version (`17.12`) confirmed.
- [ ] Current `public` table/policy/function baseline recorded.
- [ ] Previous step committed cleanly with exit code `0`.
- [ ] Exact file path, line range, and SHA-256 verified against Phase 30B §6.2.
- [ ] Execution unit complete (balanced parens/`$blocks`, trailing `;`).
- [ ] Zero unexpected objects or conflicting policy names exist.
- [ ] Recovery strategy confirmed for current staging state.

### Post-Execution Evidence Required (After Every Unit)
- Command exit code (`0`), UTC timestamp, target project ref (`ytogxunxzpqofpdlwlbe`).
- Migration filename, SHA-256, execution unit & line range.
- Created/modified object counts + read-only verification query output.
- Any warnings, notices, or errors logged verbatim *(redact any accidental secrets)*.

---

## 7. Deployment Checkpoints *(NONE Passed Yet — Zero Deployment Performed)*

- **Checkpoint A — Before First Public Migration (`NOT STARTED`):** Target `ytogxunxzpqofpdlwlbe` verified, staging `.env` isolation ready, `pg_dump`/`pg_restore` verified (`17.10`), empty `public` baseline captured, Storage strategy (`supautils` SQL Editor / UI / Support fallback) documented.
- **Checkpoint B — After Public Migrations (`NOT STARTED`):** `35` `public` tables (`35/35` RLS), `102` `public` policies (`0` dup, `0` restrictive), `14/14` custom functions `PUBLIC`/`anon` `EXECUTE = false`, `anon` `0/35` CRUD/`MAINTAIN`, `idx_learning_materials_storage_path` present, F-01 fixed.
- **Checkpoint C — After Storage Configuration (`NOT STARTED`):** Private bucket `learning-materials` (`public = false`) verified; exactly `3` `storage.objects` policies verified via `pg_policies` matching canonical `0005` L21–48 & `0014` L456–535; both `INSERT` and `UPDATE` `with_check IS NOT NULL`; zero broad/duplicate policies.
- **Checkpoint D — After Complete Rollout (`NOT STARTED`):** `0001`–`0016` verified, public + Storage invariants confirmed, offline baseline backup captured, local PG17 restore rehearsal scheduled/completed.

---

## 8. Remaining Blockers & Final Readiness Decision

| # | Blocker / Precondition | Status | Action Required |
|---|---|---|---|
| 1 | Live verification of **Storage policy DDL** (`0005` L21–48 & `0014` L456–535) via `supautils` SQL Editor/`psql` or Dashboard UI | **`POSSIBLE BUT UNVERIFIED`** | Verify during approved Mumbai deployment window; escalate to Supabase Support only if rejected with `42501` / `auth` schema error. |
| 2 | Separate **Mumbai staging `.env` configuration** | **Precondition** | Create separate gitignored staging env configs without overwriting existing `.env` files pointing to `ldxswkcqmxomyifqnwyl`. |
| 3 | **Free-tier backup / PITR limitation** | **Accepted staging constraint** | Execute offline `pg_dump` baseline after rollout + local PG17 restore rehearsal; upgrade before real student data. |

### Final Readiness Decision
**`READY WITH SPECIFIC BLOCKERS`**

Verified facts (local PG `17.10` tools, clean repo isolation, exact `0001`–`0016` split/transaction safety, official `supautils` docs) are cleanly separated from unverified live assumptions (Mumbai `supautils`/UI acceptance of our exact Storage policies). No checkpoint has been claimed as passed.

---

## 9. Explicit Safety Confirmation

- **Zero hosted Supabase connections or SQL executed:** Confirmed.
- **Zero migrations applied (`0001`–`0016` untouched):** Confirmed.
- **Zero Storage buckets or policies created/modified:** Confirmed.
- **Zero databases created, restored, reset, or deleted:** Confirmed.
- **Zero source, migration, config, or `.env` files modified:** Confirmed.
- **Zero `supabase db push` / `db reset` / `db repair` commands run:** Confirmed.
- **Zero Git operations, Gemini API calls, or project changes to `ldxswkcqmxomyifqnwyl` / `inflndryszjyyqndbfiy`:** Confirmed.
- **Zero secrets, passwords, tokens, JWTs, API keys, or connection strings exposed or requested:** Confirmed.

Stopped after generating this report. Do not begin Phase 30D or any deployment until explicitly approved.
