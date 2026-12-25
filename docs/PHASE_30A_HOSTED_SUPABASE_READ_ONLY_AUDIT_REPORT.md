# PERC — Phase 30A: Hosted Supabase Read-Only Staging Pre-Deployment Audit

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICTLY READ-ONLY (`SET LOCAL TRANSACTION READ ONLY`, `tx_read_only = on`, rolled back)  
**Hosted Migrations `0014`, `0015`, `0016`:** **ALL UNAPPLIED** (verified live)  
**Final Classification:** **READY WITH LIMITATIONS**

---

## 1. Executive Readiness Decision

**READY WITH LIMITATIONS**

The hosted Supabase database (PostgreSQL **`17.12`**) is **fully schema-, policy-, function-, and FK-compatible** with local migrations `0014`, `0015`, and `0016`:
- **All `30/30`** queried objects from `0005`–`0013` are **present live** (`missing = []`).
- **All `13/13`** queried artifacts from `0014`–`0016` are **absent live** (`present = []`).
- **All `32/32`** target policy names dropped/replaced across `0014`–`0016` exist live (`68` total `public` policies, `0` duplicates, `0` restrictive, `35/35` RLS enabled).
- **All `7/7`** `teacher_id` foreign keys reference `public.teacher_profiles(id)` (matching `0015`/`0016`).
- **All `35/35`** `public` tables are owned by `postgres`.

**Why `READY WITH LIMITATIONS` (Exact Blockers/Prerequisites Before Applying):**
1. **Storage DDL ownership blocker (`0014` §6):** `storage.objects` is owned by `supabase_storage_admin`. Live `pg_auth_members` proves `postgres` is **not** a member of `supabase_storage_admin` or `supabase_admin`. Furthermore, `supabase_storage_admin` currently lacks `USAGE` on `auth` and `SELECT` on `public.chapters` / `public.learning_materials` (`sa_auth_usage=false`, `sa_ch_sel=false`, `sa_lm_sel=false`). `0014` must be split into **Part A (`public`)** and **Part B (`storage.objects` via verified owner/elevated channel)**.
2. **Migration tracker drift:** `supabase_migrations.schema_migrations` records only `0001`–`0004`, while `0005`–`0013` objects are already present live.
3. **`supabase_admin` default ACLs:** Separate `supabase_admin` rows in `pg_default_acl` grant `arwdDxtm` to `anon` and `authenticated`; `0014`'s `ALTER DEFAULT PRIVILEGES FOR ROLE postgres` cannot modify `supabase_admin` defaults.
4. **Backup/PITR status unverified via SQL:** Automated backup/PITR retention and restore authorization depend on the Supabase Dashboard plan and must be confirmed manually before applying any migration.

---

## 2. Hosted Project Identity & PostgreSQL Version

- **Database name:** `postgres`
- **PostgreSQL version:** **`17.12`** (`server_version_num = 170012`)
- **Project ref (from Phase 29A baseline):** `ldxswkcqmxomyifqnwyl` *(no secrets, host URLs, keys, or connection strings printed)*
- **Transaction mode verified:** `tx_read_only = on` (single transaction, rolled back after metadata reads)
- **Total `public` objects:** `35` tables (`35/35` owned by `postgres`, `35/35` RLS enabled), `0` sequences, `68` active policies, `0` duplicate indexes.

---

## 3. Connection Role & Privilege Evidence

| Role | `rolsuper` | `rolbypassrls` | `rolcreaterole` | `rolcreatedb` | `rolcanlogin` |
|---|---|---|---|---|---|
| `postgres` *(session user)* | `false` | `true` | `true` | `true` | `true` |
| `supabase_admin` | `true` | `true` | `true` | `true` | `true` |
| `supabase_storage_admin` | `false` | `false` | `true` | `false` | `true` |
| `supabase_auth_admin` | `false` | `false` | `true` | `false` | `true` |
| `authenticator` | `false` | `false` | `false` | `false` | `true` |
| `service_role` | `false` | `true` | `false` | `false` | `false` |
| `authenticated` | `false` | `false` | `false` | `false` | `false` |
| `anon` | `false` | `false` | `false` | `false` | `false` |

- **Schema privileges for `postgres`:** `public` (`USAGE=true`, `CREATE=true`), `auth` (`USAGE=true`), `storage` (`USAGE=true`, `CREATE=false`).
- **Verified `pg_auth_members` (`16` rows):**
  - `postgres` is a member of: `anon`, `authenticated`, `authenticator`, `service_role`, `supabase_privileged_role`, `pg_create_subscription`, `pg_monitor`, `pg_read_all_data`, `pg_signal_backend`.
  - `postgres` is **NOT** a member of `supabase_storage_admin` or `supabase_admin`.
  - `supabase_storage_admin` is a member of `authenticator` only (`set_option=true`, `inherit_option=false`).
  - `authenticator` is a member of `anon`, `authenticated`, `service_role` (`set_option=true`, `inherit_option=false`).

---

## 4. Migration Tracking Discrepancy Analysis

- **`supabase_migrations.schema_migrations` columns:** `version (text)`, `statements (ARRAY)`, `name (text)`.
- **Recorded versions:** **`0001`, `0002`, `0003`, `0004`** only.
- **Live schema verification (`0005`–`0013`):** **`30/30` checked objects PRESENT (`missing = []`)**:
  - `0005`: `fk_users_auth_users` (`true`) + Storage `SELECT` policy (`true`).
  - `0006`: `authenticated` holds `arwdDxtm` on `35/35` tables (`true`).
  - `0007`–`0009`: `topic_doubts`, `ai_doubt_sessions`, `ai_doubt_messages`, `student_read_at`, trigger, policies (`true`).
  - `0010`: `education_board`, `other_board_name`, `chk_student_education_board`, `chk_student_other_board_name`, `idx_student_profiles_education_board`, `idx_subjects_class_active`, `idx_questions_concept_active` (`all true`).
  - `0011`: `chk_topic_doubts_status`, `chk_topic_doubts_origin_type`, all 5 indexes, `topic_doubt_messages` (`all true`).
  - `0012`: `is_chapter_mastery`, `passing_threshold_pct`, `question_role`, all 4 `CHECK` constraints, all 4 indexes (`all true`).
  - `0013`: `exposure_recorded`, all 3 `idx_sqe_*` indexes (`all true`).
- **Live verification (`0014`–`0016`):** **`13/13` checked artifacts ABSENT (`exists_live = false`)** — confirmed **unapplied**.
- **Safe recommendation (do NOT modify tracking yet):** Because `0005`–`0013` were evidently applied manually outside Supabase CLI, keep applying `0014`–`0016` cleanly via approved SQL execution without running `supabase db push` / `db reset` (which would try to re-run `0005`–`0013`!). Only reconcile `schema_migrations` separately after full verification if CLI migration management is formally adopted later. *(Note: exact historical SQL text of manually applied `0005`–`0013` cannot be cryptographically proven from object existence alone.)*

---

## 5. Storage Ownership & Permission Findings

- **All `10/10` `storage.*` tables** (`buckets`, `objects`, `migrations`, `s3_multipart_uploads*`, `bucket_lifecycle_states`, `lifecycle_abandoned_artifacts`, `buckets_analytics`, `buckets_vectors`, `vector_indexes`) are owned by **`supabase_storage_admin`** with RLS enabled.
- **Bucket:** `learning-materials` (`public = false`).
- **Table grants on `storage.objects`:** `anon_sel=true`, `auth_sel=true`, `auth_ins=true`, `auth_upd=true`, `srv_ins=true`, `pg_upd=true` (standard Supabase defaults; RLS enforces isolation).
- **Columns verified:** `owner` is **`uuid`** (`YES`), `owner_id` is **`text`** (`YES`), `id` is `uuid` (`NO`), `bucket_id`/`name` are `text` (`YES`), `metadata` is `jsonb` (`YES`).
- **Existing policies (`3`):** `SELECT` (`0005`, scoped), `INSERT` (`0003`, unscoped `admin`/`teacher`), `UPDATE` (`0003`, unscoped `admin`/`teacher`, `with_check = null`).
- **Verified `supabase_storage_admin` privileges for `0014` §6:**
  - `USAGE` on `public` = `true`, `EXECUTE` on `auth.uid()` / `is_admin()` / `current_app_role()` / `is_teacher_assigned_to_subject(uuid)` = `true`.
  - **`USAGE` on `auth` = `false`**, **`SELECT` on `public.chapters` = `false`**, **`SELECT` on `public.learning_materials` = `false`**.
- **Conclusion:** Running `0014` §6 as the `postgres` pooler role will fail with `must be owner of relation objects` (proven in Phase 29E). Running it literally as `supabase_storage_admin` without extra grants would fail on `auth` / `public.chapters` / `public.learning_materials` (unless executed by a superuser / Supabase-managed Storage policy channel). **Do not assume Dashboard SQL Editor succeeds without testing during the approved window.**

---

## 6. Database ACL & Default Privilege Findings

### Existing `public` Table Privileges (`35` tables, PG `17.12` via `has_table_privilege`)

| Role | `SELECT` | `INSERT` | `UPDATE` | `DELETE` | `TRUNCATE` | `REFERENCES` | `TRIGGER` | `MAINTAIN` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `public` | `0` | `0` | `0` | `0` | `0` | `0` | `0` | `0` |
| `anon` | `0` | `0` | `0` | `0` | **`35`** | **`35`** | **`35`** | **`35`** |
| `authenticated` | `35` | **`35`** | **`35`** | **`35`** | **`35`** | **`35`** | **`35`** | **`35`** |
| `service_role` | `35` | `35` | `35` | `35` | `35` | `35` | `35` | `35` |
| `postgres` | `35` | `35` | `35` | `35` | `35` | `35` | `35` | `35` |

### Default Privileges (`pg_default_acl` for `public` and `storage`; global = `[]`)

- `public` / `postgres` / `r`: `postgres=arwdDxtm/postgres, anon=Dxtm/postgres, authenticated=arwdDxtm/postgres, service_role=arwdDxtm/postgres`
- `public` / `supabase_admin` / `r`: `postgres=arwdDxtm/supabase_admin, anon=arwdDxtm/supabase_admin, authenticated=arwdDxtm/supabase_admin, service_role=arwdDxtm/supabase_admin`
- `public` / `supabase_admin` / `f`: `postgres=X, anon=X, authenticated=X, service_role=X`
- `storage` / `postgres` / `r`: `postgres=arwdDxtm, anon=arwdDxtm, authenticated=arwdDxtm, service_role=arwdDxtm`
- `public_explicit_table_acl`: `[]` (`0` explicit `PUBLIC` grants); `total_public_sequences = 0`.

### Custom Function `EXECUTE` Privileges (`10` existing live)

All `10` existing custom functions (`current_app_role`, `is_admin`, `is_student_owner`, `is_teacher_of_student`, `is_parent_of_student`, `is_teacher_assigned_to_subject`, `is_student_enrolled_in_subject`, `is_parent_linked_to_subject`, `guard_topic_doubts_student_update`, `set_updated_at`) are owned by `postgres` with **`pub_x=true, anon_x=true, auth_x=true, srv_x=true`**. Nine are `SECURITY DEFINER` with `search_path=public`; `set_updated_at()` is `SECURITY INVOKER` with `cfg=NONE`. Migration `0016` fixes both `PUBLIC`/`anon` `EXECUTE` and `set_updated_at()`'s `search_path`.

---

## 7. Migration `0014`–`0016` Compatibility Findings

- **Target policies:** `32/32` policies dropped/replaced across `0014` (`12`), `0015` (`10`), and `0016` (`10`) exist live with matching names and commands.
- **Foreign keys (`teacher_id`):** All `7/7` (`assignments`, `attendance`, `concept_teaching_progress`, `teacher_feedback`, `teacher_interventions`, `teacher_student_mapping`, `tests`) reference `teacher_profiles(id)` — exact match with `0015`/`0016`.
- **Dependencies:** `0014` → `0015` → `0016` strict chain (enforced by precondition guards in `0015` and `0016`).
- **Live F-01 confirmed still active:** Hosted `learning_materials_read_scoped` still leaks unpublished material metadata until `0014` Part A is applied.
- **No conflicts with existing objects:** `duplicate_indexes = []`, `idx_learning_materials_storage_path` does not exist yet, and no function signature conflicts exist.
- **Compatibility risk:** `0014` §6 (`storage.objects` policies) **cannot** run as pooler `postgres`; split into Part A (`public`) and Part B (`storage.objects`).

---

## 8. Backup & Rollback Readiness

- **Pre-deployment snapshot required before applying `0014`–`0016`:**
  1. Hosted Supabase **Dashboard backup** (or `pg_dump --schema-only` / `--schema=public` offline export).
  2. Exact offline ACL & policy snapshot (`pg_proc`, `pg_policies`, `storage.objects` policies, `pg_trigger`, `pg_class.relacl`, `pg_default_acl`).
- **Who can create/restore:** Project Owner / Org Admin in the Supabase Dashboard (cannot be verified via SQL).
- **Per-migration rollback feasibility:**
  - `0014` Part A, `0015`, `0016`: **100% atomic** inside `BEGIN; ... COMMIT;` on in-flight errors (zero non-transactional DDL). Post-commit rollback of policies/functions/triggers/index is straightforward from prior SQL definitions; **exact rollback of `0014` §7 `REVOKE`/`ALTER DEFAULT PRIVILEGES` requires the pre-deployment ACL snapshot**.
  - `0014` Part B (`storage.objects`): reversible by recreating `0003`'s `INSERT`/`UPDATE` policies via the authorized Storage-owner channel.
- **Separate authorization required:** Triggering any Dashboard backup, running any DDL/migration, or modifying Storage policies requires explicit user approval.

---

## 9. Exact Blockers & Risks

1. **BLOCKER for single-file `0014` execution:** `postgres` lacks `supabase_storage_admin` ownership; `supabase_storage_admin` lacks `auth` `USAGE` and `chapters`/`learning_materials` `SELECT` (requires split Part A + authorized Part B).
2. **HIGH (active until `0014` applied):** Live `learning_materials_read_scoped` (`0004`) column-shadowing bug (**F-01**).
3. **MEDIUM:** `supabase_migrations.schema_migrations` drift (`0001`–`0004` tracked vs `0005`–`0013` live).
4. **MEDIUM:** `supabase_admin`-owned `pg_default_acl` entries remain outside `postgres`'s control.
5. **MEDIUM:** Automated backup/PITR status not verifiable via SQL.
6. **LOW:** Live `anon` holds `TRUNCATE, TRIGGER, REFERENCES, MAINTAIN` on `35/35` tables (fixed by `0014` Part A); `10` custom functions grant `EXECUTE` to `PUBLIC`/`anon` (fixed by `0016`).

---

## 10. Recommended Staging Deployment Sequence *(All Steps Require Explicit Approval)*

1. **[Approval required]** Confirm Supabase Dashboard backup / PITR retention & save offline metadata/ACL snapshot.
2. **[Decision required]** Leave `supabase_migrations.schema_migrations` untouched during SQL rollout (do **not** run `supabase db push` or `db reset`).
3. **[Approval required]** Apply **`0014` Part A** (`public` §§1–5, `idx_learning_materials_storage_path`, §7) inside `BEGIN; ... COMMIT;` as `postgres`.
4. **[Approval required + channel verification]** Apply **`0014` Part B** (`storage.objects` §6 policies) via an authorized channel able to alter `storage.objects` policies referencing `auth`/`public`.
5. **[Approval required]** Apply **`0015_staff_and_curriculum_rls_hardening.sql`** inside `BEGIN; ... COMMIT;` as `postgres`.
6. **[Approval required]** Apply **`0016_remaining_rls_hardening.sql`** inside `BEGIN; ... COMMIT;` as `postgres`.
7. **[Read-only verification]** Confirm `102` `public` policies, `35/35` RLS, `anon` `0/35` write/`MAINTAIN`, `14/14` custom functions `pub=false, anon=false`, `storage.objects` `with_check=true`, and `learning_materials.is_published = true` in `pg_policies.qual`.
8. **[Staging test approval]** Execute live multi-role PostgREST + Storage smoke tests (Admin, Teacher, Student, Parent, Inactive, `anon`) and backend API health/flow checks.

---

## 11. Checks That Could Not Be Verified via Read-Only SQL

- Supabase Dashboard **plan tier, automated backup schedule, PITR status, and restore permissions**.
- Whether the **Supabase Dashboard SQL Editor** injects elevated permissions capable of modifying `storage.objects` policies (cannot be tested without executing DDL).
- **Exact historical SQL text** applied manually for `0005`–`0013` (only resulting object presence was verified).
- **Live multi-role PostgREST HTTP & Storage API enforcement** after `0014`–`0016` (blocked until approved deployment).
- **Hosted production query latency** under real traffic.

---

## Final Safety Confirmation

- **No hosted database modifications:** Confirmed (`tx_read_only = on`, rolled back).
- **No migrations applied (`0014`, `0015`, `0016` remain unapplied):** Confirmed.
- **No migration tracking changes:** Confirmed.
- **No policy, grant, function, or table changes:** Confirmed.
- **No records modified (zero application/PII rows read):** Confirmed.
- **No secrets, tokens, passwords, keys, or connection strings printed or exposed:** Confirmed.
- **No Git operations or deployments performed:** Confirmed.
- **No Gemini API calls:** Confirmed.

Stopped after producing this report as instructed. Do not begin Phase 30B or apply any migration until reviewed and explicitly approved.
