# PERC — Phase 30D.1: Mumbai Staging Isolation & Read-Only Baseline Preparation Report

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Target Staging Project:** `ytogxunxzpqofpdlwlbe` (Mumbai `ap-south-1`, PostgreSQL `17.12`, Free tier)  
**Mode:** LOCAL CONFIGURATION PREPARATION + READ-ONLY HOSTED PREFLIGHT  
**Migrations Applied:** **NONE** (`0001`–`0016` remain untouched & unapplied)  
**Final Decision:** **READY FOR BASELINE CAPTURE**

---

## 1. Environment Isolation Findings

- **Existing `.env` files preserved without modification:**
  - `apps/backend/.env` — untouched (references original `ldxswkcqmxomyifqnwyl`).
  - `apps/admin/.env` — untouched (references original `ldxswkcqmxomyifqnwyl`).
  - `apps/mobile/.env` — untouched (references original `ldxswkcqmxomyifqnwyl`).
- **New separate blank-placeholder staging templates created (variable names only, zero values/secrets):**
  - [apps/backend/.env.staging.example](file:///c:/Client/PERC/apps/backend/.env.staging.example)
  - [apps/admin/.env.staging.example](file:///c:/Client/PERC/apps/admin/.env.staging.example)
  - [apps/mobile/.env.staging.example](file:///c:/Client/PERC/apps/mobile/.env.staging.example)
- **Original-project protection:**
  - Zero `supabase/.temp`, `.supabase`, `supabase/config.toml`, or `.github` workflow files exist (no accidental `db push` / `db reset` / `db repair` target).
  - Staging templates clearly warn against copying credentials from `ldxswkcqmxomyifqnwyl` or `inflndryszjyyqndbfiy`.
  - No real `.env.staging` file was created yet, and zero credentials were copied, printed, or requested.

---

## 2. `.gitignore` Verification & Fix

- **Finding:** Root [`.gitignore`](file:///c:/Client/PERC/.gitignore) previously ignored `.env`, `.env.local`, and `.env.*.local` only — **`.env.staging` was NOT ignored!**
- **Fix applied:** Added strictly scoped rules to [`.gitignore`](file:///c:/Client/PERC/.gitignore):
  ```gitignore
  .env.staging
  .env.*.staging
  !.env.staging.example
  ```
- **Verification:** Any future real `.env.staging` (at root or inside `apps/*`) is now Git-ignored, while blank-placeholder `.env.staging.example` templates remain trackable.

---

## 3. Canonical Migration Hash & Execution-Range Verification

All `16` canonical files in `supabase/migrations/` were re-hashed with `SHA-256` and verified **100% identical** to Phase 30B §6.2 and Phase 30C.3 (zero discrepancies):

- **`15` public-schema units:** `0001`, `0002`, `0004`, `0005` Part A (`L6–18`), `0006`–`0013`, `0014` Part A (`L1–454` + `L537–566`), `0015`, `0016`.
- **`3` Storage units (no broad `0003` L9–25 policies included):**
  - `0003` Part A (`L5–7`): private bucket `learning-materials` only.
  - `0005` Part B (`L21–48`): final `SELECT` policy (**includes line `48` `);`**).
  - `0014` Part B (`L456–535`): final `INSERT` + `UPDATE` policies.
- Full SHA-256 checksums for all `16` files are pinned in [PHASE_30D_DEPLOYMENT_LEDGER.md](file:///c:/Client/PERC/docs/deployment/PHASE_30D_DEPLOYMENT_LEDGER.md) §1.

---

## 4. Read-Only Baseline SQL File & Validation

- **Path:** [phase30d1_read_only_baseline.sql](file:///c:/Client/PERC/docs/deployment/phase30d1_read_only_baseline.sql)
- **SHA-256:** `38C8F150DA2D43D51137BD9CE6CFB77B7CA0AE1E3D19DCBA1A5B417522A5F75E`
- **Static validation (`validate_30d1_baseline.py`):**
  - `STMTS = 1` (single `SELECT jsonb_build_object(...) AS mumbai_baseline;` statement)
  - `PAREN = 0`, `IN_SINGLE = False`, `OPEN_DOLLAR = None`, `TRAIL_SEMI = True`, `META = []`
  - `FORBIDDEN_KEYWORDS = []` (zero `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `DROP`, `TRUNCATE`, `GRANT`, `REVOKE`, `DO`, `TEMP`, `TEMPORARY`, `VACUUM`, `COPY`, `SET`, `EXECUTE`, `PERFORM`, `CALL`, `BEGIN`, `COMMIT`, `ROLLBACK` outside comments/literals)
  - **`STATIC_READ_ONLY_VALIDATION = PASS`**
- **Coverage:** Reports all `13` required sections (DB identity, extensions, `public` table summary, safe `to_regnamespace`/`to_regclass` migration-history status, table owners/RLS, `public` policies + duplicate check, custom `public` functions + `EXECUTE` grants, explicit table ACLs + `pg_default_acl`, `storage` tables/owners/RLS, `storage` policies, buckets + aggregate object counts only, `postgres` + `supabase_storage_admin` privileges/memberships/owner col types, and potential conflict objects).
- **Zero secrets/PII:** Queries catalog metadata and aggregate counts only. *(The static scan matched `password`/`secret` solely inside the header comment stating NO secrets are exposed.)*

---

## 5. Deployment Ledger

- **Path:** [PHASE_30D_DEPLOYMENT_LEDGER.md](file:///c:/Client/PERC/docs/deployment/PHASE_30D_DEPLOYMENT_LEDGER.md)
- Contains: target ref/region, `16` canonical SHA-256 checksums, exact line ranges, approved execution order (`CP-0` + Steps `1–18`), checkpoints `CP-A`–`CP-D` with required security assertions, timestamp/result/evidence columns, and explicit `STOP` rule/log.
- **Zero checkpoints marked complete** (`ALL PENDING`).

---

## 6. Exact Manual Steps to Run the Baseline Query (Mumbai SQL Editor)

1. Open the **Supabase Dashboard** and **double-check the project ref in the URL/header is strictly `ytogxunxzpqofpdlwlbe`** (Mumbai `ap-south-1`, **NOT** `ldxswkcqmxomyifqnwyl` and **NOT** `inflndryszjyyqndbfiy`).
2. Navigate to **SQL Editor → New query**.
3. Copy the entire contents of [phase30d1_read_only_baseline.sql](file:///c:/Client/PERC/docs/deployment/phase30d1_read_only_baseline.sql) and paste it into the editor.
4. Click **Run** (single read-only `SELECT`; zero writes).
5. Copy the single returned JSON value from column `mumbai_baseline` (verify it contains no credentials or PII) and share it back for review before Phase 30D.2.

---

## 7. Blockers & Discrepancies

- **`.gitignore` gap (resolved locally):** `.env.staging` was previously unignored; now fixed in [`.gitignore`](file:///c:/Client/PERC/.gitignore).
- **Canonical migration discrepancies:** **None** (`16/16` SHA-256 exact match).
- **Pending live verification (outside Phase 30D.1):** Actual execution of `0005` Part B (`L21–48`) and `0014` Part B (`L456–535`) on `storage.objects` remains unverified until an approved deployment step tests the authorized channel on Mumbai.

---

## 8. Final Decision & Explicit Safety Confirmation

### Final Decision
**`READY FOR BASELINE CAPTURE`**

### Safety Confirmation
- **No hosted database writes or connections executed:** Confirmed.
- **No migrations applied (`0001`–`0016` untouched):** Confirmed.
- **No Storage buckets or policies created or altered:** Confirmed.
- **No Supabase Auth settings changed:** Confirmed.
- **No original-project (`ldxswkcqmxomyifqnwyl`) or Ireland (`inflndryszjyyqndbfiy`) configuration modified:** Confirmed.
- **No `supabase db push`, `db reset`, or `db repair` run:** Confirmed.
- **No Git commits, pushes, resets, or branch changes performed:** Confirmed.
- **No canonical migration SQL files or existing `.env` files modified:** Confirmed.
- **No secrets, keys, tokens, or connection strings exposed or requested:** Confirmed.

Stopped after Phase 30D.1 as instructed. Please run the baseline query manually in the Mumbai SQL Editor and share the JSON output before Phase 30D.2 begins.
