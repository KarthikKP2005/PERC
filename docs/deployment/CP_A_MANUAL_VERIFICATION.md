# PERC — CP-A Manual Target Verification Instructions

**Target Project Ref:** `ytogxunxzpqofpdlwlbe`  
**Region:** Mumbai (`ap-south-1`)  
**Expected PostgreSQL:** `17.12`  
**Plan:** Supabase Free  
**Protected Projects (DO NOT SELECT):** `ldxswkcqmxomyifqnwyl`, `inflndryszjyyqndbfiy`

> **Do NOT paste, save, or send** database passwords, connection strings, JWTs, API keys, or service-role keys.

---

## Step 1 — Manual Supabase Dashboard Verification

1. Sign in to the Supabase Dashboard and open project **`ytogxunxzpqofpdlwlbe`**.
2. Confirm the **project reference** in the browser URL (`.../project/ytogxunxzpqofpdlwlbe/...`) and **Project Settings → General** matches **`ytogxunxzpqofpdlwlbe`**.
3. Confirm the **region** is **Mumbai (`ap-south-1`)**.
4. Confirm the **PostgreSQL version** is **`17.12`** (Settings → Infrastructure / Database).
5. Confirm this is the **intended fresh staging project** (not a live/production app).
6. Explicitly confirm that **neither** `ldxswkcqmxomyifqnwyl` **nor** `inflndryszjyyqndbfiy` is selected in the active browser tab.

---

## Step 2 — Run the Read-Only CP-A Preflight SQL

1. In the **`ytogxunxzpqofpdlwlbe`** Dashboard, open **SQL Editor → New query**.
2. Open `docs/deployment/phase30d2_cp_a_read_only_preflight.sql` locally and copy the **entire** contents without modification.
3. Paste into the SQL Editor and click **Run** (single read-only `SELECT` returning one JSONB cell named `cp_a_preflight`).
4. Copy the complete `cp_a_preflight` JSON output and save it locally outside Git (or paste it back into the review thread) — confirm it contains **zero** secrets, tokens, keys, or connection strings before sharing.

---

## Step 3 — CP-A Acceptance Criteria (ALL Required Before CP-A Can Pass)

| Requirement | Required Evidence | Current Status |
|---|---|---|
| Correct project ref (`ytogxunxzpqofpdlwlbe`) | Manual Dashboard verification | `PENDING` |
| Correct Mumbai region (`ap-south-1`) | Manual Dashboard verification | `PENDING` |
| PostgreSQL `17.12` | Dashboard + `cp_a_preflight.target_database.server_version` | `PENDING` |
| Fresh `public` schema (`0` tables, `0` policies, `0` conflicting objects) | `cp_a_preflight.public_schema` | `PENDING` |
| No unexpected migration tracking records | `cp_a_preflight.migration_tracking` | `PENDING` |
| No unexpected Storage bucket/policy conflicts | `cp_a_preflight.storage_state` | `PENDING` |
| Baseline `public.rls_auto_enable()` & `ensure_rls` intact | `cp_a_preflight.baseline_event_trigger` | `PENDING` |
| Environment isolation verified (original `.env` untouched; runtime `.env.staging` not configured yet) | Local inspection (Phase 30D.2) | Verified locally |
| Canonical migration hashes unchanged (`16/16`) | SHA-256 comparison (Phase 30D.2) | Verified locally |
| Recovery runbook complete (`CP_A_RECOVERY_RUNBOOK.md`) | Documentation review | Prepared |
| Free-tier limitations documented | Recovery runbook & ledger | Documented |

> If **any** item above is missing, ambiguous, or unexpected, **CP-A status is `BLOCKED`**. Do **not** proceed to Step 1 (`0001_initial_schema.sql`) until all items are reviewed and explicitly approved.
