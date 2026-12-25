# PERC — Phase 30B: Staging Deployment Preparation & Blocker Resolution

**Date:** 2026-12-23  
**Repository:** `C:\Client\PERC`  
**Mode:** LOCAL ANALYSIS + DISPOSABLE PG17 + HOSTED READ-ONLY INSPECTION (`tx_read_only = on`)  
**Canonical Migrations `0014`, `0015`, `0016`:** **UNCHANGED & UNAPPLIED**  
**Final Deployment Readiness Classification:** **READY WITH LIMITATIONS**

---

## 1. Executive Decision

**`READY WITH LIMITATIONS`**

All three canonical migrations (`0014`, `0015`, `0016`) remain unmodified, and their dependency chain (`0014` Part A → `0014` Part B → `0015` → `0016`) is verified locally on disposable PostgreSQL 17. However, **deployment is NOT yet authorized** and has the following scope split:

- **`0014` Part A (`public` schema), `0015`, and `0016`:** Fully prepared, transaction-safe, idempotent, and compatible with the hosted `postgres` role (owner of all `35/35` `public` tables and `10/10` custom functions). Ready for explicit staging approval **once Dashboard backup/PITR and offline snapshots are confirmed**.
- **`0014` Part B (`storage.objects` policies):** **`BLOCKED`** — no currently authorized execution channel is proven capable of modifying `storage.objects` policies (owned by `supabase_storage_admin`, which is outside `postgres` membership and lacks `USAGE` on schema `auth`).
- **`supabase_admin` default ACLs:** Separate `pg_default_acl` entries owned by `supabase_admin` cannot be modified by `postgres` or by migration `0014`. All `35/35` current `public` tables and `10/10` current `public` functions are owned by `postgres` (`public_tables_owned_by_sa = false`, `public_funcs_owned_by_sa = false`), so existing objects are unaffected, but future `supabase_admin`-created objects remain a residual risk unless remediated by Supabase superuser authority.

---

## 2. Migration `0014` Split Preparation & Statement Mapping

Canonical [0014_security_and_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0014_security_and_rls_hardening.sql) was **not modified**. Its exact normalized SQL was partitioned into two transaction-safe scratch artifacts (`BEGIN; ... COMMIT;`) and verified for **100% statement and normalized-token equivalence**:

| Artifact | Canonical Line Ranges | Statements | SHA-256 Checksum |
|---|---|---:|---|
| Canonical `0014_security_and_rls_hardening.sql` | `1–566` | `70` | `6C5C96F4B3D5E2D32D611ED86192206B9F411F8647A20395F60A98E04AC01B76` |
| **Part A** (`public` schema only) | `1–454`, `537–566` *(lines `455`, `536` blank)* | `66` | `D2BB580D608D0EA02C8706DD33E25CFE3C8F27E847066E9ED7E5DA67C2B8FEAF` |
| **Part B** (`storage.objects` only) | `456–535` | `4` | `7F25823E3E0BF92E2C8037FA37E3756B908D3355F678E1328576669A8F8D38D5` |

- **Normalized equivalence check:** `canon_norm == recomb_norm` → **PASS** (`66 + 4 = 70` statements; zero dropped lines; zero altered `USING` / `WITH CHECK` / `GRANT` / `REVOKE` logic).
- **Part A execution identity & prerequisites:** `postgres` (owner of all `35` `public` tables and `10` custom functions; `USAGE` + `CREATE` on `public`; `USAGE` on `auth`).
- **Part B execution identity & prerequisites:** Storage-owner / authorized elevated channel able to alter `storage.objects` policies and resolve `auth.uid()` + `public.*`. **Apply Part A first** so `idx_learning_materials_storage_path` and updated active-user/active-subject helpers exist.

### 2.1 Statement-by-Statement Mapping (`A01`–`A66` and `B01`–`B04`)

| ID(s) | Section | Statement Summary | Target Schema / Object |
|---|---|---|---|
| `A01`–`A07` | §1 | `CREATE OR REPLACE FUNCTION` (7 active-user/active-subject RLS helpers: `is_student_owner`, `is_teacher_of_student`, `is_parent_of_student`, `is_teacher_assigned_to_subject`, `is_student_enrolled_in_subject`, `is_parent_linked_to_subject`, `is_teacher_of_student_subject`) | `public` functions |
| `A08`–`A09` | §2 | `DROP POLICY IF EXISTS` + `CREATE POLICY test_attempts_student_insert` (anti-forgery + enrollment check) | `public.test_attempts` |
| `A10`–`A12` | §3 | `DROP POLICY IF EXISTS ai_messages_student_own`, `ai_messages_student_read` + `CREATE POLICY ai_messages_student_read` (`SELECT`-only) | `public.ai_doubt_messages` |
| `A13`–`A18` | §4 | `DROP` + `CREATE` `doubts_student_insert_own` (anti-spoof metadata + active curriculum), `doubts_teacher_read_assigned`, `doubts_teacher_answer_assigned` | `public.topic_doubts` |
| `A19` | §4 | `CREATE OR REPLACE FUNCTION guard_topic_doubts_student_update()` | `public` trigger fn |
| `A20`–`A25` | §4 | `DROP` + `CREATE` `doubt_messages_teacher_read`, `doubt_messages_student_insert`, `doubt_messages_teacher_insert` | `public.topic_doubt_messages` |
| `A26`–`A28` | §5 | `DROP` `teaching_progress_read_auth`, `teaching_progress_read_scoped` + `CREATE` `teaching_progress_read_scoped` | `public.concept_teaching_progress` |
| `A29`–`A30` | §5 | `DROP` + `CREATE` `taq_read_scoped` | `public.test_attempt_questions` |
| `A31`–`A32` | §5 | `DROP` + `CREATE` `learning_materials_read_scoped` (**fixes live F-01**: `learning_materials.is_published = TRUE AND c.is_published = TRUE AND c.is_active = TRUE`) | `public.learning_materials` |
| `A33`–`A37` | §5 | `DROP` `notifications_owner`, `notifications_owner_select`, `notifications_owner_mark_read` + `CREATE` `notifications_owner_select`, `notifications_owner_mark_read` (active user required) | `public.notifications` |
| `A38`–`A40` | §5 | `CREATE OR REPLACE FUNCTION guard_notifications_recipient_update()` + `DROP`/`CREATE TRIGGER trg_guard_notifications_recipient_update` (alphabetically before `trg_notifications_updated_at`) | `public.notifications` |
| `A41` | §6 (idx) | `CREATE INDEX IF NOT EXISTS idx_learning_materials_storage_path ON public.learning_materials(storage_path)` | `public.learning_materials` |
| `A42`–`A44` | §7 | `REVOKE INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES,MAINTAIN` from `PUBLIC, anon`; `REVOKE TRUNCATE,TRIGGER,REFERENCES,MAINTAIN` from `authenticated`; `ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public REVOKE ...` | `public` all tables + `postgres` defaults |
| `A45`–`A66` | §7 | Explicit per-table `REVOKE`/`GRANT` preserving `notifications` (`authenticated`: `SELECT, UPDATE`), 8 server-only tables (`authenticated`: `SELECT`), and `topic_doubt_messages` (`authenticated`: `SELECT, INSERT`; `anon`: revoked) | `public` (10 tables) |
| **`B01`–`B02`** | **§6** | **`DROP POLICY IF EXISTS` + `CREATE POLICY "Admins and Teachers can upload learning materials"` (`FOR INSERT`, active chapter + assigned subject `WITH CHECK`)** | **`storage.objects`** |
| **`B03`–`B04`** | **§6** | **`DROP POLICY IF EXISTS` + `CREATE POLICY "Admins and Teachers can update learning materials"` (`FOR UPDATE`, `USING` + `WITH CHECK`, co-teacher overwrite guard via `lm.uploaded_by` / orphan `owner`)** | **`storage.objects`** |

### 2.2 Canonical Part B SQL (Verbatim from `0014` lines `456–535`, wrapped in transaction)

```sql
BEGIN;

DROP POLICY IF EXISTS "Admins and Teachers can upload learning materials" ON storage.objects;
CREATE POLICY "Admins and Teachers can upload learning materials"
ON storage.objects FOR INSERT
WITH CHECK (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
        )
    )
);

DROP POLICY IF EXISTS "Admins and Teachers can update learning materials" ON storage.objects;
CREATE POLICY "Admins and Teachers can update learning materials"
ON storage.objects FOR UPDATE
USING (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
            AND (
                EXISTS (
                    SELECT 1 FROM public.learning_materials lm
                    WHERE lm.storage_path = storage.objects.name
                      AND lm.uploaded_by = auth.uid()
                )
                OR (
                    storage.objects.owner = auth.uid()
                    AND NOT EXISTS (
                        SELECT 1 FROM public.learning_materials lm
                        WHERE lm.storage_path = storage.objects.name
                    )
                )
            )
        )
    )
)
WITH CHECK (
    bucket_id = 'learning-materials'
    AND (
        public.is_admin()
        OR (
            public.current_app_role() = 'teacher'
            AND EXISTS (
                SELECT 1 FROM public.chapters c
                WHERE split_part(storage.objects.name, '/', 1) = c.id::text
                  AND c.is_active = TRUE
                  AND public.is_teacher_assigned_to_subject(c.subject_id)
            )
            AND (
                EXISTS (
                    SELECT 1 FROM public.learning_materials lm
                    WHERE lm.storage_path = storage.objects.name
                      AND lm.uploaded_by = auth.uid()
                )
                OR (
                    storage.objects.owner = auth.uid()
                    AND NOT EXISTS (
                        SELECT 1 FROM public.learning_materials lm
                        WHERE lm.storage_path = storage.objects.name
                    )
                )
            )
        )
    )
);

COMMIT;
```

*(Note: Part A SQL consists verbatim of lines `1–454` and `537–566` of [0014_security_and_rls_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0014_security_and_rls_hardening.sql) wrapped in `BEGIN; ... COMMIT;` — not duplicated here in full to keep the report concise; SHA-256 above pins the exact generated artifact.)*

---

## 3. Storage Execution-Channel Findings (**Task B — `PART B: BLOCKED`**)

### 3.1 Verified Hosted Read-Only Facts (`phase30b_hosted_snapshot.json`, `tx_read_only = on`)

- **Object ownership across schemas:**
  - `public`: `35` tables owned by `postgres` (`0` owned by `supabase_admin`).
  - `storage`: `10` tables owned by **`supabase_storage_admin`** (including `storage.objects`).
  - `auth`: `27` tables + `1` sequence owned by `supabase_auth_admin`.
- **Schema ACLs:**
  - `auth` (owner `supabase_admin`): `supabase_auth_admin=UC`, `dashboard_user=UC`, `postgres=U`, `anon=U`, `authenticated=U`, `service_role=U`. **`supabase_storage_admin` has NO `USAGE` on `auth`.**
  - `public` (owner `pg_database_owner`): `=U` (`PUBLIC` has `USAGE`), `postgres=U`, `anon=U`, `authenticated=U`, `service_role=U`.
  - `storage` (owner `supabase_admin`): `supabase_storage_admin=U*C*`, `postgres=U*`, `dashboard_user=UC`, `anon=U`, `authenticated=U`, `service_role=U`.
- **`storage.objects` triggers:** `protect_objects_delete` (`storage.protect_delete()`), `update_objects_updated_at` (`storage.update_updated_at_column()`).
- **Bucket `learning-materials`:** `public = false`, `file_size_limit = null`, `allowed_mime_types = null`.
- **Role memberships involving `supabase_storage_admin` / `supabase_admin`:**
  - Only `supabase_storage_admin` is a member of `authenticator` (`set_option = true`, `inherit_option = false`, granted by `supabase_admin`).
  - **No** membership grants `postgres` access to `supabase_storage_admin` or `supabase_admin`.
- **Function / table checks for `supabase_storage_admin`:**
  - `sa_pub_usage = true`, `sa_st_usage = true`, `sa_st_create = true`
  - `sa_auth_usage = false` *(even though `auth.uid()` has `PUBLIC` `EXECUTE` via `=X/supabase_auth_admin`, schema `USAGE` is missing!)*
  - `sa_is_admin = true`, `sa_cur_role = true`, `sa_t_subj = true`
  - `sa_chapters_sel = false`, `sa_lm_sel = false`, `sa_users_sel = false`
  - `authenticated` already has `SELECT` on `public.chapters` (`true`) and `public.learning_materials` (`true`).

### 3.2 Exact Minimum DDL Privilege Proof (Disposable Local PG17, `pg17_phase30b_verify.py`)

| Probe | Executing Role & Privileges | Result | Exact Error / Finding |
|---|---|---|---|
| `4a` | `hosted_pg_30b` (simulating pooler `postgres`, non-owner) | **FAIL** (`rc=3`) | `ERROR: must be owner of relation objects` |
| `4b` | `sa_storage_30b` (current hosted ACLs: `sa_auth_usage = false`) | **FAIL** (`rc=3`) | `ERROR: permission denied for schema auth` |
| `4c` | `sa_storage_30b` (`+ GRANT USAGE ON SCHEMA auth` **only**) | **PASS** (`rc=0`) | **Minimum DDL privilege proven!** PostgreSQL 17 checks `SELECT` on `public.chapters` / `public.learning_materials` at **query execution time against the caller (`authenticated`)**, not at `CREATE POLICY` time! |
| `4d` | `sa_storage_30b` (`+ auth USAGE + chapters/lm SELECT`) | **PASS** (`rc=0`) | Also passes (extra `SELECT` grants are unnecessary for DDL). |
| `4e` | `sa_storage_30b` (pass 2 idempotency) | **PASS** (`rc=0`) | Re-applying Part B succeeds cleanly. |
| `4f` | `authenticated SELECT storage.objects` *after revoking temp grants from `sa_storage_30b`* | **PASS** | Policy evaluates cleanly for `authenticated`. |

### 3.3 Why Part B Is Classified **`BLOCKED`**

Even though the *minimum* additional grant for `supabase_storage_admin` is just `USAGE` on schema `auth` (or executing as a superuser), **neither condition is currently available to the `postgres` role**:
- `postgres` is **not** a member of `supabase_storage_admin` or `supabase_admin`.
- `postgres` cannot grant `USAGE` on `auth` (owned by `supabase_admin`, and `postgres` has `U` without grant option).
- We **cannot verify via read-only SQL** whether the Supabase Dashboard SQL Editor or Storage Policy UI runs under an elevated role (`supabase_admin` / `supabase_storage_admin`) capable of executing Part B.

**Required confirmation from Supabase Project Owner / Supabase Support:**
1. Confirm the authorized channel to update `storage.objects` policies referencing `auth.uid()` (Dashboard Storage Policies UI, Dashboard SQL Editor elevated runner, or Supabase Support intervention).
2. Confirm that **after** Part B runs, `pg_policies` on `storage.objects` shows exact `WITH CHECK` clauses on both `INSERT` and `UPDATE` policies (`storage_with_check_count = 2`).
3. Do **not** alter `storage.objects` ownership or grant broad privileges as a workaround.

---

## 4. `supabase_admin` Default ACL Analysis (Task C)

### 4.1 Complete Hosted `pg_default_acl` Inventory (All Schemas; `<GLOBAL>` = empty)

| Schema | Creator (`defacl_owner`) | Object Type | Current Default ACL |
|---|---|---|---|
| `public` | `postgres` | `r` (tables) | `postgres=arwdDxtm, anon=Dxtm, authenticated=arwdDxtm, service_role=arwdDxtm` |
| `public` | `postgres` | `S` (seq) / `f` (fn) | `postgres=rwU` / `postgres=X` |
| **`public`** | **`supabase_admin`** | **`r` (tables)** | **`postgres=arwdDxtm, anon=arwdDxtm, authenticated=arwdDxtm, service_role=arwdDxtm`** |
| **`public`** | **`supabase_admin`** | **`S` (seq)** | **`postgres=rwU, anon=rwU, authenticated=rwU, service_role=rwU`** |
| **`public`** | **`supabase_admin`** | **`f` (fn)** | **`postgres=X, anon=X, authenticated=X, service_role=X`** |
| `storage` | `postgres` | `r` / `S` / `f` | `arwdDxtm` / `rwU` / `X` for `postgres, anon, authenticated, service_role` |
| `auth` | `supabase_auth_admin` | `r` / `S` / `f` | `postgres` + `dashboard_user` only (no `anon`/`authenticated`) |
| `extensions` | `supabase_admin` | `r` / `S` / `f` | `postgres` (with grant option) only |
| `graphql` / `graphql_public` | `supabase_admin` | `r` / `S` / `f` | Supabase-managed (`anon, authenticated, service_role, postgres`) |
| `realtime` | `supabase_admin` | `r` / `S` / `f` | `postgres` + `dashboard_user` only |

### 4.2 Impact & Assessment

- **Current risk:** **LOW-to-MEDIUM (future-facing).** Verified read-only that `public_tables_owned_by_sa = false` and `public_funcs_owned_by_sa = false` — **zero** existing `public` tables or functions were created by `supabase_admin`.
- **Future risk:** If `supabase_admin` ever creates a new table, sequence, or function in `public` (e.g., during a platform/extension operation), that object would automatically inherit full `arwdDxtm` (`SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER, MAINTAIN`) for `anon` and `authenticated`, and `X` on functions for `anon`.
- **Does `0014` cover both?** **NO.** `0014` §7 executes `ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public ...`, which updates `postgres`-owned defaults **only**.
- **Does fixing `supabase_admin` defaults require `supabase_admin` authority?** **YES.** `postgres` is not a member of `supabase_admin` and is not a superuser (`rolsuper = false`).
- **Could fixing it break existing application access?** **NO** for existing objects (`ALTER DEFAULT PRIVILEGES` affects **future** objects only). Future tables intentionally exposed via PostgREST would simply require explicit least-privilege `GRANT` statements.

### 4.3 Proposed Least-Privilege SQL *(REPORT ONLY — DO NOT RUN WITHOUT `supabase_admin` / SUPABASE SUPPORT)*

```sql
-- Execute ONLY via authorized supabase_admin / Supabase Support if desired:
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public
    REVOKE ALL ON TABLES FROM PUBLIC, anon, authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public
    REVOKE ALL ON SEQUENCES FROM PUBLIC, anon, authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, anon;
-- Preserve service_role and postgres defaults untouched.
```

---

## 5. Migration Tracking Strategy (Task D)

### 5.1 Current Hosted State (`supabase_migrations.schema_migrations`)

| Recorded `version` | `name` | `stmt_count` |
|---|---|---:|
| `0001` | `initial_schema` | `43` |
| `0002` | `rls_policies` | `80` |
| `0003` | `storage_buckets` | `4` |
| `0004` | `rls_hardening` | `21` |

- **`0005`–`0013`:** Not recorded in `schema_migrations`, yet **`30/30` queried objects exist live** (Phase 30A). Exact historical SQL text applied manually is **unverified**.
- **`0014`–`0016`:** Not recorded, and **`13/13` queried artifacts are absent live** (unapplied).

### 5.2 Strategy Comparison

| Approach | Risk of Replaying `0005`–`0013` | Touches `schema_migrations` Now? | Recommendation |
|---|---|---|---|
| **1. Controlled Manual SQL Deployment** (`0014` Part A → Part B → `0015` → `0016` in explicit transactions) | **None** | No | **SAFEST for this staging rollout.** Avoids unintended DDL replays and preserves tracking history until reconciled intentionally. |
| **2. Later Formal Tracking Reconciliation** (verify full `0005`–`0013` diff, then record baseline rows `0005`–`0016` via approved plan) | **None** (once done carefully) | Yes (separate future phase) | **Recommended follow-up** *after* `0014`–`0016` succeed and are smoke-tested. |
| **3. Supabase CLI `db push` / `db reset`** | **CRITICAL** — attempts to replay `0005`–`0013` or wipe data | Yes | **PROHIBITED** in the current state. |

**Evidence still needed before formal CLI reconciliation:** Full schema diff comparing local `0005`–`0013` definitions against live hosted `pg_constraint`, `pg_indexes`, `pg_policies`, and `pg_trigger` (object existence alone does not prove byte-identical SQL).

---

## 6. Backup & Rollback Readiness (Task E)

### 6.1 Pre-Deployment Checklist *(All Items Must Be Confirmed Before Any Write)*

- [ ] **Dashboard backup / PITR verification** (plan tier, retention window, latest snapshot timestamp — *currently unverified via SQL*).
- [ ] **Restore permissions** confirmed (Project Owner / Org Admin).
- [ ] **Offline schema-only export** (`pg_dump --schema-only --schema=public --schema=storage` using authorized credentials stored securely outside Git; never print connection strings).
- [ ] **Offline RLS policy snapshot** (`pg_policies` for `schemaname IN ('public', 'storage')`).
- [ ] **Offline function definitions & ACL snapshot** (`pg_proc` `prosrc`, `prosecdef`, `proconfig`, `proacl`).
- [ ] **Offline table grants & default ACL snapshot** (`pg_class.relacl`, `pg_default_acl`).
- [ ] **Offline trigger snapshot** (`pg_trigger` for `public` and `storage.objects`).
- [ ] **Exact migration file SHA-256 checksums** verified (table below).
- [ ] **Application configuration / environment backup** (backend `.env`, admin/mobile build configs backed up securely outside Git — no secrets in repo/reports).

### 6.2 Canonical Migration Checksums (`0001`–`0016`)

| File | SHA-256 |
|---|---|
| `0001_initial_schema.sql` | `A0DCCCD2423AEB44244DECDA4AC3774A19C56C06F059EA27056DAA35ECD900CE` |
| `0002_rls_policies.sql` | `05A3F67AC3CFF9C6EC64E49A4C9CCED71DB82F28AE7DC8C6EEC0FB32426B6A4B` |
| `0003_storage_buckets.sql` | `7772E99F3C1403A00CBE748447DDAB7C0EF44944ABF07842BE3850D48746026B` |
| `0004_rls_hardening.sql` | `9CB5D333016251760E39586F811CBAA765F28C60774112B8FC9DB92CCEF4FF9E` |
| `0005_storage_and_user_fk_hardening.sql` | `9CB631CF2BD12AC00A0166AA0EA4D23E347D3FE1CA87B9400F45CE5DAD76CFCA` |
| `0006_postgres_role_grants.sql` | `DA9B9AB9C3D36F423A5BAF9AC23F6B78C333C2B438B8AC822F1DE005D36F0246` |
| `0007_topic_doubts.sql` | `C09F7DB9687ABC6CB9106EF6B9769B46C2657DF9F15B4709C9EA5017E8BE4F12` |
| `0008_ai_doubt_sessions.sql` | `DF6FC373D6790DF7B2FCA0302F30BC9FFAB92B8E89BD86B4343A55A8FD4F45CA` |
| `0009_doubt_expiry_and_mark_read.sql` | `6EBA0C7930CAC106233DFCC88BEEB060EE3DB789FB23A2620DC6374F7AC6B6AB` |
| `0010_student_board_and_archive_support.sql` | `C3DF4100BDC09823A474447B150EE05A6AFAE259F1DE65E3D0AD102DE2D0F4FA` |
| `0011_doubt_threads_escalation_and_soft_expiry.sql` | `2295E4C64052B9BAD6A0B4D68658F9F48CA57E4B588522BC520C63D4F0B21F67` |
| `0012_chapter_mastery_and_progression.sql` | `87B9E214515B29C3582098E05D883550DC8E8016D8FFEAF43C0B3D525B0D86D9` |
| `0013_question_exposure_and_adaptive_revision.sql` | `23F2EC7E38AA1A145036DBE04D7343E29F8C40FF57E3C8B53C514DEED30CA2EA` |
| **`0014_security_and_rls_hardening.sql`** | **`6C5C96F4B3D5E2D32D611ED86192206B9F411F8647A20395F60A98E04AC01B76`** |
| **`0015_staff_and_curriculum_rls_hardening.sql`** | **`C51941198E7D3CD910650DC29515FEE2230AFA3E372BB460AEC96DE6DD5C08C6`** |
| **`0016_remaining_rls_hardening.sql`** | **`82F21C87ADC28D3625E3DC61C6A7B2921024AC38AB25A73C14C5A71281D4A163`** |

---

## 7. Exact Rollback Procedures (Pre-COMMIT vs Post-COMMIT)

**Pre-COMMIT rollback (all four artifacts):** Every step wraps its statements in `BEGIN; ... COMMIT;` with zero non-transactional DDL (`CREATE INDEX CONCURRENTLY` is not used). Any error prior to `COMMIT` rolls back **100% atomically** — run `ROLLBACK;` and verify zero partial changes.

**Post-COMMIT recovery (reverse order: `0016` → `0015` → `0014` Part B → `0014` Part A):**

1. **Rollback `0016`** *(as `postgres`, inside `BEGIN; ... COMMIT;`)*:
   - Restore original `USING`/`WITH CHECK` policies captured from live hosted `pg_policies`: `classes_read_auth`, `academic_calendar_read_auth`, `teacher_profiles_read`, `teaching_progress_scoped_write`, `learning_materials_teacher_write_assigned`, `users_select_self_or_admin`, `student_profiles_read_authorized`, `parent_profiles_read`, `tsm_read_scoped`, `spm_parent_read` (exact live expressions saved in `phase30b_hosted_snapshot.json`).
   - Drop `0016`-created split policies and `public.is_teacher_mapped_to_current_viewer(UUID)`.
   - Restore `set_updated_at()` definition without `SET search_path = public` (only if required by regression).
   - Restore function `EXECUTE` grants to `PUBLIC` **only** from the pre-deploy `pg_proc.proacl` snapshot if strictly needed *(note: re-granting `PUBLIC` weakens security)*.
2. **Rollback `0015`** *(as `postgres`, inside `BEGIN; ... COMMIT;`)*:
   - Restore original live hosted policies: `tests_read_auth`, `tests_staff_write`, `test_questions_staff`, `questions_staff_all`, `question_options_staff_all`, `attendance_teacher_write`, `teacher_feedback_staff_write`, `interventions_staff`, `assignments_scoped_write`, `subjects_read_auth`.
   - Drop `0015`-created split policies and `public.is_current_teacher_profile(UUID)`.
3. **Rollback `0014` Part B** *(via same authorized Storage-owner channel, inside `BEGIN; ... COMMIT;`)*:
   - Recreate `0003` policies on `storage.objects`:
     - `INSERT`: `WITH CHECK (bucket_id = 'learning-materials' AND public.current_app_role() IN ('admin', 'teacher'))`
     - `UPDATE`: `USING (bucket_id = 'learning-materials' AND public.current_app_role() IN ('admin', 'teacher'))` *(no `with_check`)*
4. **Rollback `0014` Part A** *(as `postgres`, inside `BEGIN; ... COMMIT;`)*:
   - Drop `trg_guard_notifications_recipient_update`, `guard_notifications_recipient_update()`, `idx_learning_materials_storage_path`, and `is_teacher_of_student_subject(UUID, UUID)` *(only after `0015` and `0016` are rolled back)*.
   - Restore the `6` prior helper functions from the pre-deploy `pg_proc` snapshot + `guard_topic_doubts_student_update()`.
   - Restore the `12` replaced `public` policies from the pre-deploy snapshot *(note: restoring `0004`'s `learning_materials_read_scoped` re-introduces **F-01** — prefer Dashboard PITR or forward-fix instead)*.
   - **Exact ACL rollback:** Restore `anon`/`authenticated` table grants and `postgres` `pg_default_acl` **only from the captured pre-deployment snapshot** *(do not blindly re-grant `TRUNCATE`/`TRIGGER`/`REFERENCES`/`MAINTAIN` to `anon`!)*.

---

## 8. Full Staging Deployment Runbook *(DO NOT EXECUTE WITHOUT EXPLICIT APPROVAL)*

| Step | Action | Execution Identity | Required Privileges | Command / SQL | Expected Result | Failure Condition | Rollback | Explicit Approval? |
|---:|---|---|---|---|---|---|---|---:|
| **1** | Confirm backup/PITR & restore capability | Project Owner / Org Admin | Dashboard Admin | Inspect Supabase Dashboard Backups / PITR tab | Recoverable backup confirmed + timestamp logged | No backup / unknown retention | Halt — do not proceed | **YES** |
| **2** | Capture offline metadata, ACL, policy, function & trigger snapshots | `postgres` (read-only) | Read-only catalog access | `pg_dump --schema-only` + SELECT snapshots (`pg_policies`, `pg_proc`, `pg_default_acl`, `pg_trigger`, `relacl`) | Complete encrypted offline baseline saved outside Git | Missing view/table or truncated export | Halt — re-capture | **YES** |
| **3** | Verify canonical migration SHA-256 checksums & Part A/B hashes | Operator (local) | Local file read | `Get-FileHash -Algorithm SHA256` against §2 & §6.2 tables | All hashes match exactly | Any hash mismatch | Halt — re-inspect diff | No (read-only) |
| **4** | Apply **`0014` Part A** (`public` schema) | `postgres` | Owner of `35` `public` tables + `10` functions; `USAGE`/`CREATE` on `public` | Execute Part A (`BEGIN; ... COMMIT;`, `ON_ERROR_STOP=1`) | `69` `public` policies, `idx_learning_materials_storage_path` present, `anon` `0/35` CRUD/`MAINTAIN`, F-01 fixed | Any SQL error | `ROLLBACK;` (pre-commit) or §7.4 | **YES** |
| **5** | Apply **`0014` Part B** (`storage.objects`) | **Authorized Storage-owner / elevated channel** *(currently **BLOCKED**)* | Owner of `storage.objects` + `USAGE` on `auth`/`public` + `EXECUTE` on 4 helpers | Execute Part B (`BEGIN; ... COMMIT;`, `ON_ERROR_STOP=1`) | `3` `storage.objects` policies, `storage_with_check_count = 2` | `must be owner` or `permission denied for schema auth` | `ROLLBACK;` (pre-commit) or §7.3 | **YES + Channel Verification** |
| **6** | Apply **`0015`** | `postgres` | Same as Step 4; requires `0014` Part A | Execute `BEGIN; \i 0015_...sql; COMMIT;` | `97` `public` policies; `is_current_teacher_profile(uuid)` created | Guard error or SQL error | `ROLLBACK;` (pre-commit) or §7.2 | **YES** |
| **7** | Apply **`0016`** | `postgres` | Same as Step 4; requires `0014` + `0015` | Execute `BEGIN; \i 0016_...sql; COMMIT;` | `102` `public` policies; `14/14` custom fns `pub=false, anon=false`; `set_updated_at()` `search_path=public` | Guard error or SQL error | `ROLLBACK;` (pre-commit) or §7.1 | **YES** |
| **8** | Read-only post-deploy metadata verification | `postgres` (read-only) | Catalog `SELECT` | Query `pg_policies`, `pg_tables`, `pg_proc`, `has_table_privilege`, `idx_learning_materials_storage_path` | `102` public policies, `35/35` RLS, `3` storage policies (`2` `with_check`), `anon` `0/35` write/`MAINTAIN`, `14/14` custom fns secured, F-01 fixed | Any mismatch vs expected | Freeze & diagnose; apply §7 if severe | No (read-only) |
| **9** | Multi-role staging smoke tests | Test accounts (Admin, Teacher, Student, Parent, Inactive, `anon`) | Staging JWTs + backend health | Test read/write boundaries & FastAPI flows without altering prod records | All positive/negative checks pass; zero cross-role leaks | Any unexpected allow/deny or 500 error | Roll back offending step per §7 | **YES** |

---

## 9. Unresolved Blockers & Responsible Party

| # | Blocker / Risk | Severity | Status | Responsible Party |
|---|---|---|---|---|
| 1 | Authorized execution channel for **`0014` Part B** (`storage.objects` owner + `auth` schema `USAGE`) | **BLOCKER** (for Part B) | Open — unverified | Supabase Project Owner / Supabase Support |
| 2 | Live **F-01** (`learning_materials_read_scoped` shadowing bug) | **HIGH** | Open until Part A deployed | User approval for Step 4 |
| 3 | Dashboard **backup / PITR** retention & restore permissions | **MEDIUM** | Unverified via SQL | Supabase Project Owner / Org Admin |
| 4 | `supabase_migrations.schema_migrations` drift (`0001`–`0004` vs `0005`–`0013` live) | **MEDIUM** | Deferred safely (manual SQL rollout) | Team lead (future reconciliation phase) |
| 5 | `supabase_admin` `pg_default_acl` entries (`arwdDxtm` on future objects) | **LOW-MEDIUM** | Open (0 current objects affected) | Supabase Support / `supabase_admin` |

---

## 10. Local Consistency & Regression Summary (Task G)

- **Canonical migrations `0014`–`0016`:** Verified **unchanged** (`16` total files in `supabase/migrations/`; SHA-256 hashes match §6.2).
- **Split equivalence:** `0014` Part A (`66` stmts) + Part B (`4` stmts) = `70` canonical statements; normalized SQL **PASS**.
- **Disposable PG17 split execution (`pg17_phase30b_verify.py`, `PG17_30B_RC=0`):**
  - Part A rollback test: `68` policies restored (**PASS**).
  - Part A pass 1 & pass 2 idempotency as non-superuser owner: `69` policies (**PASS**).
  - Part B `4a`–`4e` exact privilege probes confirmed `USAGE` on `auth` + `storage.objects` ownership is the minimum DDL requirement (**PASS**).
  - Full chain `Part A → Part B → 0015 → 0016`: `public_policies=102`, `storage_policies=3`, `storage_with_check_count=2`, `idx_lm_path=1`, `rls_enabled_tables=35`, `anon_maintain=0`, `anon_crud=0`, `f01_check_ok=1`, post-revoke `authenticated SELECT storage.objects` **PASS**. *(Note: local PG17 reported `funcs_total=50, funcs_pub_or_anon_exec=36` due to `36` `pgcrypto` extension functions in local `public`; all `14/14` PERC custom functions are `pub=false, anon=false`.)*
  - Disposable PG17 cluster stopped cleanly (`pg_ctl: no server running`).
- **Backend pytest migration & security tests (`task-424`):** `test_phase18a_migration_0014_static.py`, `test_phase29c_material_security.py`, `test_phase29f_migration_0015_static.py`, `test_phase29h_migration_0016_static.py` → **`5 passed, 1 benign deprecation warning in 9.21s`**.
- **Prior full local application regression (Phase 29H; zero source changes in Phases 30A–30B):** Backend `44 passed`, Admin `tsc -b && vite build` passed, Mobile `typecheck` passed, Expo Android export passed.

---

## 11. Required Approvals & Final Classification

- **Required explicit approvals before Phase 30C / execution:**
  1. Approval of Dashboard backup/PITR readiness and offline snapshot capture (Steps 1–2).
  2. Approval to execute `0014` Part A, `0015`, and `0016` via controlled manual SQL rollout (Steps 4, 6, 7).
  3. Separate verification & approval of the authorized execution channel for `0014` Part B (Step 5).
  4. Approval for post-deploy live staging multi-role smoke tests (Step 9).
- **Final Classification:** **`READY WITH LIMITATIONS`** (`0014` Part A / `0015` / `0016` prepared; `0014` Part B **`BLOCKED`** pending Storage-owner channel confirmation).

---

## 12. Final Safety Confirmation

- **No hosted database modifications:** Confirmed (`tx_read_only = on`, single transaction rolled back).
- **No migrations applied (`0014`, `0015`, `0016` remain unapplied & unchanged):** Confirmed.
- **No migration tracking changes:** Confirmed.
- **No grants, policies, functions, or tables modified:** Confirmed.
- **No backups or restores initiated:** Confirmed.
- **No secrets, tokens, passwords, keys, hostnames, or connection strings exposed:** Confirmed.
- **No Git mutations performed:** Confirmed.
- **No application deployment performed:** Confirmed.
- **No Gemini API calls made:** Confirmed.
- **Disposable local PG17 cluster stopped:** Confirmed (`pg_ctl: no server running`).

Stopped after generating this report. Do not begin Phase 30C or apply any migration until reviewed and explicitly approved.
