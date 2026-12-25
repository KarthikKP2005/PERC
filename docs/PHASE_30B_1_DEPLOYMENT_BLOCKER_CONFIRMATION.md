# PERC — Phase 30B.1: Deployment Blocker Confirmation & Staging Authorization Readiness

**Audit Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** STRICTLY READ-ONLY AUDIT (local files + hosted catalog `tx_read_only = on`)  
**Target Hosted Supabase Project:** `ldxswkcqmxomyifqnwyl`  
**Migrations `0014` Part A, `0014` Part B, `0015`, `0016`:** **ALL UNAPPLIED & UNMODIFIED**  
**Final Readiness Decision:** **BLOCKED**

---

## 1. Executive Summary & Final Decision

**`BLOCKED`** — one or more critical prerequisites for a safe staging deployment remain unresolved (`Staging target confirmation`, `Backup/PITR readiness`, `Restore permission`, and `Storage Part B execution channel`).

This phase did **not** authorize or execute any deployment. All findings rely strictly on verified read-only local files and catalog/aggregate queries (`tx_read_only = on`, rolled back cleanly). Where Dashboard or owner-only information was inaccessible, the item is recorded as `UNVERIFIED` without workarounds.

---

## 2. Exact Checks Performed

1. **Local configuration & repo inspection (non-secret only):**
   - Verified `apps/backend/app/core/config.py` and loaded non-secret `APP_ENV` flag (`development`), presence flags (`has_db_url=True`, `has_supa_url=True`), and region (`ap-northeast-1`).
   - Verified `supabase` CLI is **not** installed locally and no Supabase plugin account is connected.
   - Reviewed prior project baseline reports (`PHASE_23A`, `PHASE_23C`, `PHASE_29A`, `PHASE_30A`, `PHASE_30B`).
2. **Hosted read-only database inspection (`phase30b1_readonly_counts.json`, `tx_read_only = on`, rolled back):**
   - Session identity (`postgres`, PG `17.12`, `tx_read_only = on`).
   - Non-PII aggregate counts and timestamp windows only (`public.users` grouped by `role`/`is_active`, `auth.users` count/timestamps, `test_attempts`, `topic_doubts`, `ai_doubt_sessions`, `learning_materials`, `notifications`, `classes`, `storage.objects`). **Zero emails, IDs, names, or PII rows were read.**
   - Role capability and membership checks for `dashboard_user`, `postgres`, `supabase_admin`, and `supabase_storage_admin`.
   - `supabase_migrations.schema_migrations` versions (`0001`–`0004`).
   - Combined with verified Phase 30B catalog snapshot (`phase30b_hosted_snapshot.json`) for `pg_default_acl`, `storage.objects` ownership, and `auth` schema ACLs.
3. **Hosted Supabase Dashboard inspection (attempted read-only via browser tool):**
   - **Unavailable / Blocked:** Browser automation could not attach to Chrome (`DevToolsActivePort` not found because Chrome remote debugging is not enabled). Zero Dashboard pages were opened and zero settings were modified.

---

## 3. Deployment Target Confirmation

| Attribute | Observed Evidence | Source |
|---|---|---|
| **Project ID** | `ldxswkcqmxomyifqnwyl` | Repo baseline (`PHASE_23A` / `PHASE_23C` / `PHASE_29A`) |
| **Region** | `ap-northeast-1` | Non-secret host region check |
| **PostgreSQL Version** | `17.12` (`postgres` database) | Hosted read-only SQL |
| **`APP_ENV` (backend `.env`)** | `development` *(NOT `staging`)* | Non-secret config flag |
| **Designations in prior docs** | Referenced as Day 7–8 dev/verification DB and used for Phase 23C "staging sync" — **no formal owner designation found** | `PHASE_23A` / `PHASE_23C` |
| **Explicit owner confirmation** | **NONE** — not confirmed as Staging in this session | Unverified |

**Non-PII Aggregate Evidence Regarding Production Users (`tx_read_only = on`):**
- `auth.users`: **`6`** total accounts (`first_created: 2026-12-16 10:14:38 UTC`, `last_sign_in: 2026-12-22 05:59:57 UTC`).
- `public.users` (all `is_active = true`): `admin`: `1`, `parent`: `1`, `student`: `2`, `teacher`: `2` (all created `2026-12-16` to `2026-12-17`).
- Activity totals: `classes`: `1`, `test_attempts`: `22` (`2026-12-16`–`2026-12-22`), `topic_doubts`: `1`, `ai_doubt_sessions`: `1`, `learning_materials`: `28`, `notifications`: `6` (`2026-12-16`–`2026-12-17`).
- `storage.objects`: **`0` rows** (no uploaded Storage files exist in `learning-materials` or any bucket).

**Assessment:** Current data shape is strongly consistent with internal **Development / Test** accounts rather than live production users. Per policy, `APP_ENV=development` alone is **not** treated as proof of designation — explicit project-owner confirmation is required to designate `ldxswkcqmxomyifqnwyl` as **Development** vs **Staging** (or **Production**).

---

## 4. Backup & Recovery Readiness

Because Supabase Dashboard access was unavailable (Chrome remote debugging disabled; no `supabase` CLI; no Supabase plugin account), **all Dashboard-only backup items are `UNVERIFIED`**:

| Check | Status |
|---|---|
| Automated / daily backups enabled | `UNVERIFIED` |
| Latest available backup timestamp | `UNVERIFIED` |
| Point-in-Time Recovery (PITR) enabled | `UNVERIFIED` |
| Project owner restore permissions | `UNVERIFIED` |
| Recoverable restore point exists pre-migration | `UNVERIFIED` |
| Backup covers database + Storage state | `UNVERIFIED` *(note: live SQL verified `storage.objects` currently has `0` rows, so only bucket/policy metadata exists in Storage right now)* |

**Exact information the project owner must confirm in Supabase Dashboard:**
1. Organization plan tier (`Free` / `Pro` / `Team` / `Enterprise`).
2. **Database → Backups → Scheduled Backups:** enabled status, latest backup timestamp, and retention days.
3. **Database → Backups → Point in Time:** enabled or disabled/unavailable.
4. **Organization → Team:** confirm who holds `Owner` / `Admin` permission to trigger a restore.
5. Confirm whether a fresh pre-migration logical schema/ACL export (`pg_dump --schema-only`) will also be captured offline outside Git before any execution.

---

## 5. Storage Migration Execution Capability (`0014` Part B)

Verified read-only from hosted catalogs (`phase30b_hosted_snapshot.json` & `phase30b1_readonly_counts.json`):

| Role | `rolsuper` | `rolbypassrls` | `rolcreaterole` | `rolcanlogin` | Member of `supabase_storage_admin`? | Member of `supabase_admin`? |
|---|---:|---:|---:|---:|---:|---:|
| `postgres` | `false` | `true` | `true` | `true` | **`false`** | **`false`** |
| `dashboard_user` | `false` | `false` | `true` | `false` | **`false`** | **`false`** |
| `supabase_storage_admin` | `false` | `false` | `true` | `true` | *(self)* | `false` |
| `supabase_admin` | `true` | `true` | `true` | `true` | *(superuser)* | *(self)* |

- **Storage ownership:** All `10/10` `storage.*` tables (including `storage.objects`) are owned by `supabase_storage_admin`.
- **Minimum DDL gap proven in Phase 30B (local PG17):** `postgres` fails (`must be owner of relation objects`), and `supabase_storage_admin` fails under current hosted ACLs (`permission denied for schema auth`) because `sa_auth_usage = false`. Adding `USAGE` on `auth` alone satisfies PG17 `CREATE POLICY` checks (`rc=0`); `SELECT` on `public.chapters` / `public.learning_materials` is evaluated at query time against `authenticated`.
- **Available execution mechanism:** **NONE proven** for `0014` Part B. Neither `postgres` nor `dashboard_user` holds membership in `supabase_storage_admin` or `supabase_admin`, and SQL Editor / Dashboard Storage Policy UI effective privileges cannot be verified without executing DDL or confirming with Supabase.
- **Supabase Support / Owner Action Required:** Confirm whether the Supabase **Dashboard Storage Policies UI** or **SQL Editor** can apply `0014` Part B under platform-managed elevation (without changing `storage.objects` ownership), or whether **Supabase Support** intervention is required to grant/apply the policy update.

---

## 6. `supabase_admin` Default ACL Risk

Verified read-only from hosted catalogs (`phase30b_hosted_snapshot.json`):

- **Current impact:** **`0` existing objects affected** (`public_tables_owned_by_sa = false`, `public_funcs_owned_by_sa = false`; all `35/35` `public` tables and `10/10` custom functions are owned by `postgres`).
- **Future-object risk:** **Remains present (LOW-to-MEDIUM).** Separate `pg_default_acl` entries for `defacl_owner = supabase_admin` in schema `public` still grant `arwdDxtm` on future tables, `rwU` on future sequences, and `X` on future functions to `anon` and `authenticated`. Migration `0014` §7 alters `postgres` defaults only and cannot touch `supabase_admin` defaults.
- **Authorized resolution path:** Requires `supabase_admin` / Supabase Support execution (since `postgres` and `dashboard_user` are not members of `supabase_admin`). Cannot be resolved via the ordinary `postgres` pooler role prior to deployment.
- **Can it be safely deferred past initial `0014` Part A / `0015` / `0016` rollout?** Yes as a non-critical future-object risk, provided any new tables/functions are created by `postgres` (not `supabase_admin`) or explicitly hardened afterward.

---

## 7. Migration Tracking & Deployment Safety

Verified live (`phase30b1_readonly_counts.json` + `phase30a_hosted_snapshot.json`):

- **`supabase_migrations.schema_migrations`:** Contains **`0001` (`initial_schema`), `0002` (`rls_policies`), `0003` (`storage_buckets`), `0004` (`rls_hardening`)** only.
- **`0005`–`0013`:** Not tracked, but **`30/30` queried objects exist live** (`missing = []`).
- **`0014`–`0016`:** Not tracked, and **`13/13` queried artifacts are absent live** (all **unapplied**).
- **Prepared strategy (safe):** Controlled manual SQL execution (`0014` Part A → authorized `0014` Part B → `0015` → `0016`) inside explicit transactions (`BEGIN; ... COMMIT;`) **without modifying `schema_migrations`**. Do **not** run `supabase db push`, `db reset`, or `db repair` (would attempt to replay `0005`–`0013`).
- **Remaining uncertainty:** Exact historical SQL text used to manually apply `0005`–`0013` has not been diffed byte-for-byte against local files; full reconciliation into `schema_migrations` remains a separate deferred phase after `0014`–`0016` deployment.

---

## 8. Final Blocker Register

| Blocker | Status | Evidence | Required owner action |
|---|---|---|---|
| **Staging target confirmation** | **UNVERIFIED** | Project `ldxswkcqmxomyifqnwyl` (`ap-northeast-1`), `APP_ENV=development`. Aggregate counts (`6` `auth.users`, `22` `test_attempts`, `28` `learning_materials`, `0` `storage.objects`) resemble dev/test data with no evidence of production users, but no explicit owner designation exists. | Explicitly confirm in writing whether `ldxswkcqmxomyifqnwyl` is designated as **Staging** (not Production) and approve it as the migration target. |
| **Backup/PITR readiness** | **UNVERIFIED** | Dashboard unavailable (Chrome remote debugging disabled; no `supabase` CLI / plugin). Cannot inspect Scheduled Backups, retention, latest timestamp, or PITR status via read-only SQL. | Check Dashboard → **Database → Backups** (Scheduled Backups & PITR tabs); record plan tier, enabled status, latest backup timestamp, retention window, and approve offline `pg_dump --schema-only` snapshot. |
| **Restore permission** | **UNVERIFIED** | Dashboard **Organization → Team** roles are inaccessible without Dashboard access. | Confirm which account holds **Owner / Admin** restore privileges and confirm restore readiness prior to any write. |
| **Storage Part B execution channel** | **BLOCKED** | `storage.objects` (`10/10` `storage.*` tables) owned by `supabase_storage_admin`. Neither `postgres` nor `dashboard_user` is a member of `supabase_storage_admin` or `supabase_admin`; `supabase_storage_admin` lacks `USAGE` on `auth`. No authorized execution channel is proven. | Confirm via Supabase Dashboard UI / Supabase Support which authorized channel can execute `0014` Part B (`storage.objects` policies referencing `auth.uid()`), or open a Supabase Support request if needed. |
| **`supabase_admin` default ACL** | **UNVERIFIED** | `0` existing `public` objects owned by `supabase_admin` (`public_tables_owned_by_sa=false`, `public_funcs_owned_by_sa=false`). Future-object defaults remain broad (`arwdDxtm`) and outside `postgres` control; owner-side execution path unconfirmed. | Confirm with Supabase Support whether to apply the documented `ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin` cleanup or formally accept/defer it as a future-object risk. |
| **Migration tracking strategy** | **VERIFIED** | Live tracker holds `0001`–`0004`; `30/30` `0005`–`0013` objects exist; `13/13` `0014`–`0016` artifacts absent. Manual SQL deployment strategy (`0014` Part A → Part B → `0015` → `0016`) avoids replaying `0005`–`0013` and leaves `schema_migrations` intact. | Approve manual SQL rollout (explicitly forbid `supabase db push` / `db reset`); schedule byte-level `0005`–`0013` diff and formal tracking reconciliation for a later phase. |

---

## 9. Final Readiness Decision

**`BLOCKED`**

Per §8 criteria, critical prerequisites remain unresolved (`Staging target confirmation`, `Backup/PITR readiness`, `Restore permission` = `UNVERIFIED`; `Storage Part B execution channel` = `BLOCKED`). Do **not** begin Phase 30C or apply any migration until the project owner resolves and confirms the actions in §8 above.

*(Note: Once Staging target, Backup/PITR, and Restore permissions are confirmed, `0014` Part A, `0015`, and `0016` could be evaluated separately for approved execution even while `0014` Part B awaits Storage-channel resolution — **only if** explicitly authorized by the project owner.)*

---

## 10. Explicit Safety Confirmation

- **No hosted database modifications:** Confirmed (`tx_read_only = on`, rolled back cleanly).
- **No migrations applied (`0014` Part A, `0014` Part B, `0015`, `0016` remain unapplied):** Confirmed.
- **No migration tracking changes (`schema_migrations` untouched):** Confirmed.
- **No Supabase settings, policies, permissions, secrets, or environment variables modified:** Confirmed.
- **No `supabase db push`, `db reset`, `db repair`, or reconciliation run:** Confirmed.
- **No source files or migration files modified:** Confirmed.
- **No PII rows read (aggregate counts & timestamps only):** Confirmed.
- **No credentials, access tokens, API keys, hostnames, or connection strings printed or exposed:** Confirmed.
- **No Git operations, deployments, or Gemini API calls performed:** Confirmed.

Stopped after creating this report as instructed.
