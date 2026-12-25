# PERC — Phase 30D: Mumbai Staging Deployment Ledger

**Target Supabase Project Ref:** `ytogxunxzpqofpdlwlbe`  
**Region:** Mumbai (`ap-south-1`)  
**Expected PostgreSQL Version:** `17.12`  
**Plan:** Supabase Free *(no automated daily backups / no PITR)*  
**Protected Projects (DO NOT TOUCH):** `ldxswkcqmxomyifqnwyl` (original), `inflndryszjyyqndbfiy` (Ireland)  
**Ledger Status:** **`NOT STARTED — ZERO CHECKPOINTS COMPLETE`**

> **STOP RULE:** Any failed, partial, unexpected, or unverified execution unit **immediately halts** the rollout. Record the exact error/evidence in Section 3, and assess recovery using read-only catalog verification before any retry, rollback, or continuation is authorized. Do **not** proceed to subsequent rows until resolved and re-approved.

---

## 1. Canonical Migration Checksums & Approved Execution Order (`0001`–`0016`)

*Broad `0003` Storage policies (`lines 9–25`) are intentionally **excluded / skipped**.*

| Step | Execution Unit | Canonical File & Line Range | SHA-256 (Canonical File) | Target / Role | Status | UTC Timestamp | Result / Exit Code | Evidence / Notes |
|---:|---|---|---|---|---|---|---|---|
| **CP-0** | **Initial Read-Only Baseline** | `docs/deployment/phase30d1_read_only_baseline.sql` | `38C8F150DA2D43D51137BD9CE6CFB77B7CA0AE1E3D19DCBA1A5B417522A5F75E` | `ytogxunxzpqofpdlwlbe` / `postgres` (read-only) | `PENDING` | — | — | Confirm `0` `public` tables, PG `17.12`, `0` conflicts |
| **1** | `0001` | `0001_initial_schema.sql` (full, `L1–439`) | `A0DCCCD2423AEB44244DECDA4AC3774A19C56C06F059EA27056DAA35ECD900CE` | `public` / `postgres` | `PENDING` | — | — | Expect `28` tables, `12` idx, `28` triggers |
| **2** | `0002` | `0002_rls_policies.sql` (full, `L1–308`) | `05A3F67AC3CFF9C6EC64E49A4C9CCED71DB82F28AE7DC8C6EEC0FB32426B6A4B` | `public` / `postgres` | `PENDING` | — | — | Expect `28/28` RLS, `5` helpers, `47` policies |
| **3** | `0004` | `0004_rls_hardening.sql` (full, `L1–207`) | `9CB5D333016251760E39586F811CBAA765F28C60774112B8FC9DB92CCEF4FF9E` | `public` / `postgres` | `PENDING` | — | — | Expect `3` helpers, `57` policies *(F-01 active until Step 13)* |
| **4** | `0005` Part A (FK) | `0005_storage_and_user_fk_hardening.sql` (`L6–18`) | `9CB631CF2BD12AC00A0166AA0EA4D23E347D3FE1CA87B9400F45CE5DAD76CFCA` | `public.users` → `auth.users` / `postgres` | `PENDING` | — | — | Expect `fk_users_auth_users` exists |
| **5** | `0006` | `0006_postgres_role_grants.sql` (full, `L1–18`) | `DA9B9AB9C3D36F423A5BAF9AC23F6B78C333C2B438B8AC822F1DE005D36F0246` | `public` / `postgres` | `PENDING` | — | — | Expect `authenticated` CRUD + default ACL set; `0006:L13` executes `GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO authenticated, service_role;`, affecting pre-existing `public.rls_auto_enable()` |
| **6** | `0007` | `0007_topic_doubts.sql` (full, `L1–61`) | `C09F7DB9687ABC6CB9106EF6B9769B46C2657DF9F15B4709C9EA5017E8BE4F12` | `public` / `postgres` | `PENDING` | — | — | Expect `topic_doubts` + `6` policies |
| **7** | `0008` | `0008_ai_doubt_sessions.sql` (full, `L1–81`) | `DF6FC373D6790DF7B2FCA0302F30BC9FFAB92B8E89BD86B4343A55A8FD4F45CA` | `public` / `postgres` | `PENDING` | — | — | Expect `ai_doubt_sessions`, `ai_doubt_messages` |
| **8** | `0009` | `0009_doubt_expiry_and_mark_read.sql` (full, `L1–48`) | `6EBA0C7930CAC106233DFCC88BEEB060EE3DB789FB23A2620DC6374F7AC6B6AB` | `public` / `postgres` | `PENDING` | — | — | Expect `student_read_at` + guard trigger |
| **9** | `0010` | `0010_student_board_and_archive_support.sql` (full, `L1–58`) | `C3DF4100BDC09823A474447B150EE05A6AFAE259F1DE65E3D0AD102DE2D0F4FA` | `public` / `postgres` | `PENDING` | — | — | Expect `2` cols, `2` `CHECK`s, `3` idx |
| **10** | `0011` | `0011_doubt_threads_escalation_and_soft_expiry.sql` (full, `L1–173`) | `2295E4C64052B9BAD6A0B4D68658F9F48CA57E4B588522BC520C63D4F0B21F67` | `public` / `postgres` | `PENDING` | — | — | Expect `topic_doubt_messages` + `5` policies |
| **11** | `0012` | `0012_chapter_mastery_and_progression.sql` (full, `L1–190`) | `87B9E214515B29C3582098E05D883550DC8E8016D8FFEAF43C0B3D525B0D86D9` | `public` / `postgres` | `PENDING` | — | — | Expect `test_attempt_questions`, `student_chapter_mastery` |
| **12** | `0013` | `0013_question_exposure_and_adaptive_revision.sql` (full, `L1–67`) | `23F2EC7E38AA1A145036DBE04D7343E29F8C40FF57E3C8B53C514DEED30CA2EA` | `public` / `postgres` | `PENDING` | — | — | Expect `student_question_exposure`, `exposure_recorded` |
| **13** | `0014` Part A | `0014_security_and_rls_hardening.sql` (`L1–454` + `L537–566`) | `6C5C96F4B3D5E2D32D611ED86192206B9F411F8647A20395F60A98E04AC01B76` | `public` / `postgres` | `PENDING` | — | — | Expect `35/35` RLS, `69` policies, `idx_lm_path`, F-01 fixed, `anon` `0/35` CRUD/`MAINTAIN` |
| **14** | `0003` Part A (Bucket) | `0003_storage_buckets.sql` (`L5–7` only; **skip `L9–25`**) | `7772E99F3C1403A00CBE748447DDAB7C0EF44944ABF07842BE3850D48746026B` | `storage.buckets` / UI or `postgres` | `PENDING` | — | — | Private bucket `learning-materials` (`public = false`) |
| **15** | `0005` Part B (`SELECT`) | `0005_storage_and_user_fk_hardening.sql` (`L21–48`) | `9CB631CF2BD12AC00A0166AA0EA4D23E347D3FE1CA87B9400F45CE5DAD76CFCA` | `storage.objects` / Authorized channel | `PENDING` | — | — | `"Scoped users can read authorized learning materials"` (`SELECT`) |
| **16** | `0014` Part B (`INSERT`/`UPDATE`) | `0014_security_and_rls_hardening.sql` (`L456–535`) | `6C5C96F4B3D5E2D32D611ED86192206B9F411F8647A20395F60A98E04AC01B76` | `storage.objects` / Authorized channel | `PENDING` | — | — | `INSERT` + `UPDATE` policies with `WITH CHECK` |
| **17** | `0015` | `0015_staff_and_curriculum_rls_hardening.sql` (full, `L1–724`) | `C51941198E7D3CD910650DC29515FEE2230AFA3E372BB460AEC96DE6DD5C08C6` | `public` / `postgres` | `PENDING` | — | — | Expect `97` `public` policies, `is_current_teacher_profile(uuid)` |
| **18** | `0016` | `0016_remaining_rls_hardening.sql` (full, `L1–427`) | `82F21C87ADC28D3625E3DC61C6A7B2921024AC38AB25A73C14C5A71281D4A163` | `public` / `postgres` | `PENDING` | — | — | Expect `102` `public` policies, `14/14` named PERC fns secured (`+1` baseline `rls_auto_enable()`; `15` total) |

---

## 1A. Pre-Existing Baseline Function & Event Trigger (Do Not Alter)

Verified on Mumbai `ytogxunxzpqofpdlwlbe` prior to deployment (Phase 30D.1 baseline captured `2026-12-23`; Phase 30D.1.1 hosted diagnostic; Phase 30D.1.2 static migration compatibility audit):

| Attribute | Verified Baseline Value |
|---|---|
| **Function** | `public.rls_auto_enable()` |
| **Owner** | `postgres` |
| **Security Mode** | `SECURITY DEFINER` |
| **Search Path** | `pg_catalog, pg_temp` |
| **Event Trigger** | `ensure_rls` |
| **Event** | `ddl_command_end` *(auto-enables RLS on `CREATE TABLE`, `CREATE TABLE AS`, `SELECT INTO` in `public`)* |
| **Enabled State** | `ORIGIN_ENABLED` |
| **Extension Membership** | None |
| **Baseline `EXECUTE` Privilege** | Granted to `PUBLIC` by default |
| **Expected `0006` ACL Side Effect** | `0006_postgres_role_grants.sql:L13` runs `GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO authenticated, service_role;`, which adds explicit `authenticated` and `service_role` `EXECUTE` entries to `public.rls_auto_enable()` (`PUBLIC` remains unchanged; `0015`/`0016` revoke `PUBLIC`/`anon` only on PERC's `14` named functions). |

---

## 2. Deployment Checkpoints & Required Post-Migration Security Assertions

| Checkpoint | Required Assertions | Status | UTC Timestamp | Evidence / Sign-Off |
|---|---|---|---|---|
| **CP-A: Pre-Deployment Baseline** | **Evidence-backed reconciliation (no fabricated timestamps):** **(a) Manual Dashboard confirmation (user-supplied, no UTC timestamp recorded in repo):** target project `ytogxunxzpqofpdlwlbe`, region `ap-south-1`, PostgreSQL `17.12`, intended fresh staging project (protected projects `ldxswkcqmxomyifqnwyl` / `inflndryszjyyqndbfiy` excluded). **(b) SQL preflight / baseline evidence (previously supplied Phase 30D.1 baseline `2026-12-23` + Phase 30D.1.1 hosted diagnostic):** PostgreSQL `17.12`, `0` `public` tables, `0` `public` policies, migration tracking (`supabase_migrations`) absent, Storage `0` buckets / `0` objects / `0` policies, baseline `public.rls_auto_enable()` (`postgres`, `SECURITY DEFINER`, `pg_catalog, pg_temp`) and event trigger `ensure_rls` (`ddl_command_end`, `ORIGIN_ENABLED`) intact. **(c) Local verification (Phase 30D.2 + reconciliation check):** `16/16` canonical migration SHA-256 hashes verified unchanged, environment isolation verified locally (`.env.staging.example` blank templates + `.gitignore` rules protecting `.env.staging` and `.env.*.staging`; staging runtime credentials remain unconfigured), `pg_dump (PostgreSQL) 17.10` installed locally (`17.12` preferred for planned PG `17.12` backup/rehearsal), Free-tier backup limitations documented (no automated daily backups / no PITR assumed), recovery runbook corrected (`CP_A_RECOVERY_RUNBOOK.md`). **Unresolved / missing for full CP-A sign-off:** no saved `cp_a_preflight` JSON output from `phase30d2_cp_a_read_only_preflight.sql` with execution UTC timestamp is archived in-repo, and no UTC timestamp is recorded for the manual Dashboard confirmation. | `PENDING` | — | Reconciled — awaiting archived `cp_a_preflight` output & explicit sign-off |
| **CP-B: Public Schema Complete (Steps 1–13, 17–18)** | **Public schema:** `35` `public` tables, `35/35` RLS enabled, `102` `public` policies (`0` duplicates, `0` unexpected restrictive policies), `anon` `0/35` CRUD/`MAINTAIN`, `set_updated_at()` pinned `search_path=public`, `learning_materials.is_published = true` in `pg_policies.qual`, `idx_learning_materials_storage_path` exists. **PERC function security (14 named functions — excludes pre-existing `rls_auto_enable()`):** `current_app_role`, `guard_notifications_recipient_update`, `guard_topic_doubts_student_update`, `is_admin`, `is_current_teacher_profile`, `is_parent_linked_to_subject`, `is_parent_of_student`, `is_student_enrolled_in_subject`, `is_student_owner`, `is_teacher_assigned_to_subject`, `is_teacher_mapped_to_current_viewer`, `is_teacher_of_student`, `is_teacher_of_student_subject`, `set_updated_at` — all `14/14` have `exec_public=false`, `exec_anon=false`, `exec_authenticated=true`, `exec_service_role=true`. **Pre-existing function (NOT one of the 14 PERC functions; `15` total in `public`):** exactly `1` additional `public.rls_auto_enable()`, owner `postgres`, `SECURITY DEFINER`, `search_path=pg_catalog, pg_temp`, definition matches recorded baseline, event trigger `ensure_rls` remains `ORIGIN_ENABLED`, and expected `0006:L13` wildcard grant side effect (`GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO authenticated, service_role;`) recorded. | `PENDING` | — | — |
| **CP-C: Storage Setup Complete (Steps 14–16)** | Private bucket `learning-materials` (`public=false`); **exactly `3`** `storage.objects` policies (`SELECT`, `INSERT`, `UPDATE`); both `INSERT` & `UPDATE` have `with_check IS NOT NULL`; zero broad `0003` or duplicate policies | `PENDING` | — | — |
| **CP-D: Rollout Baseline Backup & Rehearsal** | **Free-tier limitations:** no automated daily backups and no PITR assumed (backup/restore readiness is **not** achieved yet). Pending actual offline `pg_dump -Fc --schema=public` + catalog JSON snapshot stored encrypted outside Git (using preferred PostgreSQL `17.12` client if upgraded) **and** a completed, evidenced disposable local PostgreSQL restore rehearsal. | `PENDING` | — | — |

---

## 3. Execution Failure / STOP Log

| Timestamp | Step | Error / Discrepancy | Zero Partial Commit Verified? | Resolution / Approval to Resume |
|---|---|---|---|---|
| *(none — not started)* | — | — | — | — |

---

## 4. Evidence Traceability

- **Phase 30D.1:** Mumbai read-only baseline captured `2026-12-23` (via `docs/deployment/phase30d1_read_only_baseline.sql`).
- **Phase 30D.1.1:** Hosted read-only diagnostic confirming `public.rls_auto_enable()` definition, ACL, extension status, and `ensure_rls` event trigger association.
- **Phase 30D.1.2:** Local static migration compatibility audit (`0001`–`0016`) confirming compatibility with `ensure_rls` and identifying the `14` PERC vs `15` total `public` function verification adjustment and `0006:L13` wildcard grant side effect.
- **Phase 30D.1.3:** Documentation-only ledger update (`2026-12-23`) incorporating `rls_auto_enable()` baseline and adjusted `CP-B` checks.
- **Phase 30D.1.4:** Documentation consistency cleanup (`2026-12-23`): reordered Sections 3 and 4, updated `CP-A` (`pg_dump 17.10` qualification + staging credentials not yet configured) and `CP-D` (explicit Free-tier limitations), strengthened STOP rule, and validated unique Steps `1–18` and `CP-A`–`CP-D` rows.
- **Phase 30D.2:** CP-A pre-deployment preparation (`2026-12-23`): created `docs/deployment/phase30d2_cp_a_read_only_preflight.sql`, `docs/deployment/CP_A_RECOVERY_RUNBOOK.md`, and `docs/deployment/CP_A_MANUAL_VERIFICATION.md`; re-verified local PG client `17.10`, staging isolation, and `16/16` canonical migration hashes. Checkpoints `CP-A` through `CP-D` remain `PENDING` until live read-only preflight and deployment evidence are supplied.
- **CP-A Reconciliation & Runbook Correction (documentation-only):** Reconciled previously supplied CP-A evidence in Section 2, explicitly distinguishing **manual Dashboard confirmation** (user-supplied, no UTC timestamp archived) from **SQL preflight/baseline evidence** (Phase 30D.1 / 30D.1.1) and **local checks** (`16/16` SHA-256 hashes re-verified unchanged, environment isolation, Free-tier limitations, corrected `CP_A_RECOVERY_RUNBOOK.md`). No timestamps were fabricated; `CP-A` remains `PENDING` pending an archived `cp_a_preflight` JSON output with UTC timestamp and explicit owner sign-off. `CP-B`, `CP-C`, and `CP-D` remain `PENDING`.
