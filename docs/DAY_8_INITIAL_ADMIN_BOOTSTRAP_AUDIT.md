# PERC — Initial Admin Account Bootstrap Audit

**Audit Date:** 2026-12-16  
**Scope:** Read-only architecture and security audit for bootstrapping the first `admin` account in the existing PERC environment (no code, schema, RLS, or database modifications performed).

---

## 1. Existing Authentication, Schema & Authorization Findings

### 1.1 JWT Verification & FastAPI User Resolution
- **JWT Decoding ([apps/backend/app/core/security.py](file:///c:/Client/PERC/apps/backend/app/core/security.py#L23-L90)):**
  - `decode_supabase_jwt()` verifies asymmetric `ES256` / `RS256` tokens against `{SUPABASE_URL}/auth/v1/.well-known/jwks.json`, enforces `aud = settings.supabase_jwt_audience` (`authenticated`), enforces `issuer = {SUPABASE_URL}/auth/v1`, and rejects symmetric `HS256` tokens unless `SUPABASE_ALLOW_HS256=true`.
- **User Lookup & Role Enforcement ([apps/backend/app/core/security.py](file:///c:/Client/PERC/apps/backend/app/core/security.py#L92-L140)):**
  - `get_current_user()` extracts `sub` (UUID) from the verified JWT and executes `db.get(User, user_uuid)` against `public.users`.
  - If no row exists in `public.users` or `user.is_active` is `False`, FastAPI returns **`HTTP 403 Forbidden`** (`"User profile not found or inactive."`), even if Supabase Auth login succeeded.
  - `require_roles(*allowed_roles)` checks `current_user.role` directly from `public.users.role` (it does **not** trust `user_metadata.role` in the JWT).
- **Session Endpoint ([apps/backend/app/api/v1/router.py](file:///c:/Client/PERC/apps/backend/app/api/v1/router.py#L40-L61)):**
  - `GET /api/v1/auth/me` returns `UserSessionOut` (`id`, `email`, `full_name`, `phone`, `role`, `is_active`, `profile_id`).
  - Profile lookup runs for `student` (`StudentProfile`), `teacher` (`TeacherProfile`), and `parent` (`ParentProfile`). For `admin`, `profile_id` is `None` (there is no `admin_profiles` table).

### 1.2 Frontend Session Flow
- **Admin Web ([apps/admin/src/context/AuthContext.tsx](file:///c:/Client/PERC/apps/admin/src/context/AuthContext.tsx#L21-L80), [apps/admin/src/pages/LoginPage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/LoginPage.tsx), [apps/admin/src/api/client.ts](file:///c:/Client/PERC/apps/admin/src/api/client.ts#L176-L209)):**
  - `signIn(email, password)` validates `email` (must contain `@`) and `password` (minimum `6` characters), calls `supabase.auth.signInWithPassword({ email, password })`, and then immediately calls `fetchCurrentSession()` (`GET /api/v1/auth/me`) with `Authorization: Bearer <access_token>`.
  - If `profile.role !== 'admin'`, the Admin Web client signs out and displays `"Access denied: Admin credentials are required for the web portal."`
- **Mobile App ([apps/mobile/src/context/AuthContext.tsx](file:///c:/Client/PERC/apps/mobile/src/context/AuthContext.tsx#L38-L48)):**
  - Explicitly rejects `admin` accounts (`"Admin accounts should sign in through the Admin Web Dashboard."`) and accepts only `student`, `teacher`, and `parent`.

### 1.3 `public.users` Schema, Foreign Keys & RLS Policies
- **Table Definition ([supabase/migrations/0001_initial_schema.sql](file:///c:/Client/PERC/supabase/migrations/0001_initial_schema.sql#L20-L29)):**
  - Columns on `public.users`:
    - `id UUID PRIMARY KEY`
    - `email TEXT NOT NULL UNIQUE`
    - `full_name TEXT NOT NULL`
    - `phone TEXT` (nullable)
    - `role TEXT NOT NULL CHECK (role IN ('admin', 'teacher', 'student', 'parent'))`
    - `is_active BOOLEAN NOT NULL DEFAULT TRUE`
    - `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
    - `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()` (auto-updated via `trg_users_updated_at`)
- **Foreign Key Constraint ([supabase/migrations/0005_storage_and_user_fk_hardening.sql](file:///c:/Client/PERC/supabase/migrations/0005_storage_and_user_fk_hardening.sql#L5-L18)):**
  - `fk_users_auth_users` enforces `FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE`.
  - Consequently, an `auth.users` record **must exist first** before inserting into `public.users` with the exact same `id`.
- **No Auto-Sync Trigger on `auth.users`:**
  - Migrations `0001` through `0006` contain no trigger on `auth.users` that inserts into `public.users`.
- **RLS Helper Functions & Policies ([supabase/migrations/0002_rls_policies.sql](file:///c:/Client/PERC/supabase/migrations/0002_rls_policies.sql#L6-L28), [L109-L113](file:///c:/Client/PERC/supabase/migrations/0002_rls_policies.sql#L109-L113)):**
  - `public.current_app_role()` and `public.is_admin()` are `SECURITY DEFINER` SQL functions querying `public.users WHERE id = auth.uid() AND is_active = TRUE`.
  - Policies on `public.users`:
    - `users_select_self_or_admin`: `FOR SELECT USING (id = auth.uid() OR public.is_admin())`
    - `users_admin_all`: `FOR ALL USING (public.is_admin()) WITH CHECK (public.is_admin())`
  - Because RLS is enabled on `public.users` and `is_admin()` requires an active `admin` row in `public.users`, unauthenticated or non-admin Supabase client / PostgREST calls cannot self-register an admin row.

### 1.4 Existing Provisioning Endpoints & Seeds
- **Backend Provisioning Endpoints ([apps/backend/app/api/v1/admin_academic.py](file:///c:/Client/PERC/apps/backend/app/api/v1/admin_academic.py#L146-L178), [apps/backend/app/services/academic_service.py](file:///c:/Client/PERC/apps/backend/app/services/academic_service.py#L267-L445), [apps/backend/app/services/auth_provisioning.py](file:///c:/Client/PERC/apps/backend/app/services/auth_provisioning.py#L11-L65)):**
  - `POST /api/v1/admin/students` and `POST /api/v1/admin/teachers` call `provision_supabase_auth_user()` (using `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` against `/auth/v1/admin/users`) and then insert `public.users` + role profile rows.
  - Both endpoints are protected by `admin_guard` (`Depends(require_roles("admin"))`), and **neither** creates an `admin` account.
  - There is **no** `/auth/register`, `/bootstrap`, or `POST /api/v1/admin/admins` endpoint in `api_router`.
- **Seed Template ([supabase/seed/0001_day1_roles_template.sql](file:///c:/Client/PERC/supabase/seed/0001_day1_roles_template.sql)):**
  - Documents the intended pattern: create the user in Supabase Auth first, then bind their UUID in `public.users`.

---

## 2. Direct Determination Summary

| Question | Finding |
| :--- | :--- |
| Does an initial Admin bootstrap mechanism already exist? | **No.** There is no automatic bootstrap endpoint, CLI script, or `auth.users` trigger. Only a manual SQL template ([0001_day1_roles_template.sql](file:///c:/Client/PERC/supabase/seed/0001_day1_roles_template.sql)) exists. |
| Can an Admin be provisioned directly through Supabase Auth Admin API? | **Partly (Step 1 only).** `POST /auth/v1/admin/users` (or Supabase Dashboard → Authentication → Users) creates `auth.users`, but does **not** create `public.users`. Logging in with only an `auth.users` row fails at FastAPI `/api/v1/auth/me` with `403 Forbidden`. |
| Is a matching `public.users` profile created automatically or separately? | **Must be created separately** for the initial Admin (using the same UUID `id` from `auth.users`, `role = 'admin'`, `is_active = TRUE`). No `admin_profiles` table exists or is needed. |
| Does an existing protected endpoint require an Admin account before it can create other users? | **Yes.** `POST /api/v1/admin/students` and `POST /api/v1/admin/teachers` enforce `Depends(require_roles("admin"))`, so an active `admin` must already exist in both `auth.users` and `public.users` before those APIs can be used. |

---

## 3. Recommended Safest Bootstrap Procedure

Because there is no database trigger and `fk_users_auth_users` enforces `public.users(id) -> auth.users(id)`, the safest, zero-schema-change, RLS-preserving bootstrap consists of **two ordered steps**:

### Step 1 — Create the Supabase Auth User (`auth.users`)
Choose **either** Method 1A (Dashboard UI) or Method 1B (Supabase Auth Admin API):

- **Method 1A — Supabase Dashboard (Recommended when running interactively):**
  1. Open Supabase Project `ldxswkcqmxomyifqnwyl` → **Authentication → Users → Add user → Create new user**.
  2. Enter your chosen Admin email and password (minimum `6` characters; password is stored hashed in `auth.users` and never stored in `public.users` or repo files).
  3. Enable **Auto Confirm User** (`email_confirm = true`).
  4. Click **Create user** and note the generated **User UID** (`auth.users.id`).

- **Method 1B — Supabase Auth Admin API (Server-side / secure terminal only; never expose service-role key to frontend):**
  - **Endpoint:** `POST https://ldxswkcqmxomyifqnwyl.supabase.co/auth/v1/admin/users`
  - **Required Config (`apps/backend/.env`):** `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
  - **Headers:**
    - `apikey: <SUPABASE_SERVICE_ROLE_KEY>`
    - `Authorization: Bearer <SUPABASE_SERVICE_ROLE_KEY>`
    - `Content-Type: application/json`
  - **Request Payload:**
    ```json
    {
      "email": "<admin-email>",
      "password": "<chosen-strong-password>",
      "email_confirm": true,
      "user_metadata": {
        "full_name": "Platform Admin",
        "role": "admin"
      }
    }
    ```
  - Capture the returned `id` (UUID) from the HTTP `200`/`201` response. *(If HTTP `422` indicates the email already exists in `auth.users`, query `GET /auth/v1/admin/users` to reuse the existing UID instead of creating duplicates.)*

### Step 2 — Insert the Matching `public.users` Record
Execute in **Supabase Dashboard → SQL Editor** (or via a privileged `DATABASE_URL` connection—never via unauthenticated/anon PostgREST, which is correctly blocked by `users_admin_all` RLS):

```sql
INSERT INTO public.users (id, email, full_name, role, is_active)
SELECT
    au.id,
    LOWER(au.email),
    'Platform Admin',
    'admin',
    TRUE
FROM auth.users au
WHERE LOWER(au.email) = LOWER('<admin-email>')
ON CONFLICT (id) DO NOTHING;
```

**Why this query is safe:**
- Links strictly to the existing `auth.users.id`, satisfying `fk_users_auth_users`.
- Normalizes `email` with `LOWER(...)` to match `academic_service.py` conventions and avoid duplicate case-variant conflicts on the `UNIQUE` index.
- Uses `ON CONFLICT (id) DO NOTHING` so re-running it never duplicates records (verify first that `<admin-email>` does not already belong to a different `id` in `public.users`).
- Does **not** disable RLS or alter any schema/policies.

*(Note: Once this initial Admin is bootstrapped, subsequent Student, Teacher, and Parent accounts should be created through `POST /api/v1/admin/students` and `POST /api/v1/admin/teachers`—while noting that `provision_supabase_auth_user()` currently assigns a random temporary password for API-created accounts until a password-invite or recovery flow is added.)*

---

## 4. Verification Checklist (Post-Bootstrap)

After completing Steps 1 and 2, verify all 5 conditions:

1. **`auth.users` Verification (SQL Editor / Auth Dashboard):**
   ```sql
   SELECT id, email, email_confirmed_at
   FROM auth.users
   WHERE LOWER(email) = LOWER('<admin-email>');
   ```
   Confirm one row exists and `email_confirmed_at IS NOT NULL`.

2. **1:1 `public.users` & Role Verification (SQL Editor):**
   ```sql
   SELECT u.id, u.email, u.role, u.is_active, (u.id = au.id) AS auth_id_match
   FROM public.users u
   JOIN auth.users au ON au.id = u.id
   WHERE LOWER(u.email) = LOWER('<admin-email>');
   ```
   Confirm `role = 'admin'`, `is_active = TRUE`, and `auth_id_match = TRUE`.

3. **Admin Login Screen Verification ([apps/admin/src/pages/LoginPage.tsx](file:///c:/Client/PERC/apps/admin/src/pages/LoginPage.tsx)):**
   - Ensure the FastAPI backend is running and reachable at `VITE_API_BASE_URL` (in `apps/admin/.env`) with the Admin Web origin permitted by `CORS_ORIGINS` (in `apps/backend/.env`).
   - Sign in on the Admin login screen using `<admin-email>` and the password set in Step 1.
   - Verify browser network calls show:
     - Supabase `/auth/v1/token?grant_type=password` returns `200 OK` with an `ES256` JWT (`aud: "authenticated"`).
     - FastAPI `GET /api/v1/auth/me` returns `200 OK` with `"role": "admin"`, `"is_active": true`, `"profile_id": null`.
   - Confirm the UI transitions from the Login page to the Admin Dashboard overview.

4. **Admin-Only API & Dashboard Features Verification:**
   - Verify `GET /api/v1/admin/overview` returns `200 OK`.
   - Verify `GET /api/v1/admin/classes` returns `200 OK` (confirming `require_roles("admin")` succeeds and the Academic Management view loads).

5. **Role Boundary Sanity Check (Optional):**
   - Confirm attempting to sign in with the Admin account on the Mobile app is denied by [apps/mobile/src/context/AuthContext.tsx](file:///c:/Client/PERC/apps/mobile/src/context/AuthContext.tsx#L40-L44) (`"Admin accounts should sign in through the Admin Web Dashboard."`).

---

## 5. Status & Next Step

- **Files Modified:** None (read-only audit only; report created at [docs/DAY_8_INITIAL_ADMIN_BOOTSTRAP_AUDIT.md](file:///c:/Client/PERC/docs/DAY_8_INITIAL_ADMIN_BOOTSTRAP_AUDIT.md)).
- **Database Changes Made:** None.
- **Awaiting User Approval:** Ready to execute Step 1 + Step 2 to bootstrap the first Admin account once you approve and specify the desired Admin email (and confirm how you want to set/receive the initial password cleanly without exposing it in logs or reports).
