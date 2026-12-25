# PERC — CP-A Recovery Runbook (Fresh Mumbai Staging `ytogxunxzpqofpdlwlbe`)

**Target Project Ref:** `ytogxunxzpqofpdlwlbe` | **Region:** `ap-south-1` | **PostgreSQL:** `17.12` | **Plan:** Supabase Free  
**Protected Projects (NEVER use as recovery targets or run SQL against):**
- `ldxswkcqmxomyifqnwyl` (original project)
- `inflndryszjyyqndbfiy` (earlier Ireland project)

---

## Key Concept Distinctions (Not Interchangeable)

| Mechanism | What It Does | What It Does **NOT** Do |
|---|---|---|
| **Transaction rollback** (`--single-transaction` / `ROLLBACK`) | Atomically undoes uncommitted DDL/DML inside a single running transaction on error | Does **not** recover committed migrations, Storage objects, or platform state |
| **Catalog-based state verification** | Read-only inspection of `pg_tables`, `pg_policies`, `pg_proc`, `pg_trigger`, `pg_event_trigger`, `storage.*` to establish exact facts | Does **not** restore or repair anything |
| **Forward repair** | Narrowly scoped, reviewed SQL patch that fixes a committed partial/incorrect state | Does **not** reconstruct deleted data or replace a backup |
| **Actual backup restoration** | Restores a previously captured, tested `pg_dump` archive (plus separate Storage file-byte sync & Auth recovery if data exists) | **Not yet available** for this deployment (see Recovery Limitations below) |

---

## Recovery Scenario A — Public Migration Fails Inside a Transaction

**Recommended execution command for public-schema SQL units (`0001`–`0016`):**

```text
psql -v ON_ERROR_STOP=1 --single-transaction -f <execution-unit>
```

*(Supply connection target and credentials strictly outside the command line via environment variables / `.pgpass` / prompt. Never print or commit credentials.)*

> **Important SQL Editor Caveat:** Do **not** assume the Supabase Dashboard SQL Editor provides the same strict stop-on-first-error and automatic rollback guarantees as `psql -v ON_ERROR_STOP=1 --single-transaction`. **Issuing `ROLLBACK;` in the SQL Editor cannot undo statements that have already been committed** (including statements auto-committed individually or committed prior to the failing statement).

**Procedure on failure:**
1. **Stop execution immediately.**
2. **Capture the exact SQL error message, SQLSTATE, and process exit code** (plus UTC timestamp and failing unit name/line range). Record in Section 3 of `PHASE_30D_DEPLOYMENT_LEDGER.md`.
3. **Do NOT continue** to the next execution unit.
4. **Verify actual transaction state before choosing any rollback or recovery option.** Confirm whether an active/aborted transaction block is still open (`psql` non-zero exit with `--single-transaction` rolls back the uncommitted transaction; in SQL Editor, do **not** assume `ROLLBACK;` reversed prior committed statements — check state read-only first).
5. **Run read-only catalog inspection** (`pg_tables`, `pg_policies`, `pg_proc`, `pg_constraint`, `pg_indexes`, `pg_trigger`, `pg_event_trigger`) to determine exactly what is present or absent before deciding between rollback, forward repair, or retry.
6. **Compare actual catalog state against the pre-execution baseline** captured at `CP-0` / prior committed step (preserving baseline `public.rls_auto_enable()` and `ensure_rls` untouched).
7. **Only consider a retry** after (a) transaction state and read-only catalog inspection are recorded, (b) the root cause is understood and fixed/documented, and (c) zero unexpected partial state has been verified read-only.

---

## Recovery Scenario B — Unexpected Partial State (Objects Remain After Failure)

1. **Stop all rollout activity immediately.**
2. **Record:** target project ref (`ytogxunxzpqofpdlwlbe`), failing execution unit & line range, UTC timestamp, exact SQL error, and observed catalog state.
3. **Capture read-only evidence** of affected tables, columns, constraints, indexes, functions, triggers, RLS flags, policies, and ACLs/default privileges.
4. **Determine exactly which statements committed** vs which did not.
5. **Do NOT blindly rerun** the migration (especially non-idempotent units: `0001`, `0002`, `0004`, `0005` Part B, `0010`).
6. **Do NOT blindly drop objects** or manually reverse SQL.
7. **Propose a narrowly scoped repair or recovery procedure** for written review.
8. **Require explicit user approval** before executing *any* corrective hosted write.

---

## Recovery Scenario C — Storage Configuration Failure

Bucket creation (`0003` Part A, `L5–7`) and Storage policy creation (`0005` Part B `L21–48`, `0014` Part B `L456–535`) may use separate execution channels.

Handle each failure mode separately:

- **Bucket created, `SELECT` policy missing:** Stop. Verify bucket `learning-materials` is `public = false` via read-only catalog. Do not upload files (private bucket with zero policies denies client access safely). Investigate channel (`supautils` SQL Editor vs Dashboard Storage Policies UI vs Supabase Support).
- **`SELECT` policy created, `INSERT`/`UPDATE` policy creation fails:** Stop. Verify **complete** compiled policy state via `pg_policies` on `storage.objects` (all policy names, `cmd`, `roles`, `permissive`, `qual`, and `with_check`). Private bucket remains protected against unauthorized client uploads/overwrites while `INSERT`/`UPDATE` are missing. **Note:** `DROP POLICY IF EXISTS` alone does **not** establish whole-unit idempotency — partial commits, permission errors, missing helper dependencies, or mid-unit failures can still leave inconsistent policy state. Complete read-only policy-state verification and resolve the root cause before any retry of `0014` Part B is authorized.
- **Unexpected or duplicate Storage policies:** Stop. Capture full `pg_policies` output for `schemaname = 'storage'`. Do **not** drop policies without explicit approval. Propose exact policy-name cleanup for review.
- **Storage permission or ownership error (`42501` / `must be owner of relation objects` / `permission denied for schema auth`):** Stop. Capture exact SQLSTATE and role context. Confirm no `ALTER TABLE storage.objects` statement was included (`0005` L21–48 and `0014` L456–535 contain none). Escalate to Dashboard Storage Policies UI or Supabase Support if both SQL channels reject DDL.

**Rules for ALL Scenario C failures:**
- Stop immediately.
- Verify transaction state and inspect **complete** read-only catalogs (`storage.buckets`, `pg_policies` including `cmd`, `roles`, `permissive`, `qual`, `with_check`, and `pg_class`) before retrying any Storage policy execution unit.
- Do **not** treat `DROP POLICY IF EXISTS` alone as proof of whole-unit idempotency.
- Preserve the observed state.
- **Do NOT delete buckets or policies without explicit authorization.**
- **Do NOT run broad `0003` policy SQL (`L9–25`).**
- **Do NOT modify, disable, or drop baseline `public.rls_auto_enable()` or event trigger `ensure_rls`.**

---

## Recovery Scenario D — Unexpected Project or Environment

If at **any** point the project reference (`ytogxunxzpqofpdlwlbe`), region (`ap-south-1`), PostgreSQL version (`17.12`), or execution role (`postgres`) does **not** match the approved target:

1. **Stop immediately.**
2. **Do NOT execute SQL** (not even further migration statements).
3. **Do NOT attempt to repair, alter, or "clean up" the wrong environment.**
4. Require manual investigation, evidence review, and fresh explicit approval.

---

## Recovery Limitations (Explicit Free-Tier Disclosure)

- **Supabase Free tier:** No automated daily backups are assumed.
- **Point-in-Time Recovery (PITR):** Not assumed available on Supabase Free.
- **Current backup status:** **No verified backup currently exists** for `ytogxunxzpqofpdlwlbe` (`CP-D` remains `PENDING`).
- **Fresh staging data status:** No PERC tables or data currently exist on `ytogxunxzpqofpdlwlbe` according to the recorded Phase 30D.1 baseline.
- **Transaction rollback ≠ backup:** Rolling back an aborted transaction does not protect against a previously committed bad change or accidental destructive statement.
- **`pg_dump --schema=public` ≠ complete Supabase platform backup:** Excludes `auth.*` users/sessions, `storage.buckets`/`storage.objects` metadata, actual S3 Storage file bytes, cluster roles/`supabase_admin` defaults, and Dashboard configuration.
- **Local client version note:** Local `pg_dump` / `psql` / `pg_restore` are currently **`17.10`** (`17.12` client is preferred for PG `17.12` backup and restore rehearsal). `CP-D` cannot pass until an actual offline backup and local PostgreSQL restore rehearsal are completed and evidenced.
- **Protected projects:** **Never** use `ldxswkcqmxomyifqnwyl` (original) or `inflndryszjyyqndbfiy` (Ireland) as a recovery target or source.
- **Protected baseline objects:** **Never** modify, disable, or drop pre-existing `public.rls_auto_enable()` or event trigger `ensure_rls` (`ORIGIN_ENABLED`).
- **Prohibited policy SQL:** **Never** execute broad `0003` Storage policy SQL (`0003_storage_buckets.sql`, lines `9–25`).
