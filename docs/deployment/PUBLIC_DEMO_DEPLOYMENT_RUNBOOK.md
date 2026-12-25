# PERC — Public Demo Deployment Runbook

**Target Database:** Mumbai Supabase staging **`ytogxunxzpqofpdlwlbe`** (`ap-south-1`, PG `17.12`, Free)  
**Protected Projects (NEVER USE):** `ldxswkcqmxomyifqnwyl` (original), `inflndryszjyyqndbfiy` (Ireland)  
**Status:** **Deployment artifacts prepared locally — awaiting hosted DB setup & provider sign-in.**

---

## 1. Recommended Low-Cost / Free Public Demo Architecture

| Layer | Provider (Recommended) | Tier / Cost | Key Free-Tier Limitations | Artifact Created |
|---|---|---|---|---|
| **FastAPI Backend** | **Render Web Service** (Docker, Singapore) | **Free (`$0/mo`)** | `512 MB` RAM; sleeps after `15 min` idle (`~30–60s` cold start — open `/api/v1/health` 2 min before demos). *Upgrade option:* Render Starter (`$7/mo`) or Railway Hobby (`$5/mo`) for always-on. | [Dockerfile](file:///c:/Client/PERC/apps/backend/Dockerfile), [`.dockerignore`](file:///c:/Client/PERC/apps/backend/.dockerignore), [render.yaml](file:///c:/Client/PERC/render.yaml) |
| **Admin Dashboard** | **Vercel** *(or Cloudflare Pages)* | **Free (`$0/mo`)** | Automatic HTTPS & CDN; Hobby plan is for personal/demo use. | [vercel.json](file:///c:/Client/PERC/apps/admin/vercel.json), [\_redirects](file:///c:/Client/PERC/apps/admin/public/_redirects) |
| **Android Demo APK** | **Expo EAS Build** (`preview` profile) | **Free (`$0/mo`)** | Up to `30` builds/month (queued); produces direct installable `.apk` link & QR code (no Play Store required). | [eas.json](file:///c:/Client/PERC/apps/mobile/eas.json), [app.json](file:///c:/Client/PERC/apps/mobile/app.json) |
| **DB, Auth & Storage** | **Supabase Mumbai (`ytogxunxzpqofpdlwlbe`)** | **Free (`$0/mo`)** | `500 MB` DB, `1 GB` Storage; pauses after `7 days` inactivity; no automated daily backups / no PITR. | Existing migrations `0001`–`0016` (`CP-A`–`CP-D` pending approval) |

---

## 2. Environment Variables (Placeholders Only — Configure in Provider Dashboards)

### A. Backend — Render Environment Variables
*(Set all `sync: false` secrets securely in Render Dashboard. **Never** copy values from `ldxswkcqmxomyifqnwyl` or `inflndryszjyyqndbfiy`.)*

```env
APP_NAME=PERC API
APP_ENV=staging
API_V1_PREFIX=/api/v1
DATABASE_URL=<mumbai-pooler-or-direct-postgres-url>
SUPABASE_URL=https://ytogxunxzpqofpdlwlbe.supabase.co
SUPABASE_ANON_KEY=<mumbai-anon-key>
SUPABASE_SERVICE_ROLE_KEY=<mumbai-service-role-key>
SUPABASE_JWT_SECRET=<mumbai-jwt-secret>
SUPABASE_JWT_AUDIENCE=authenticated
SUPABASE_ALLOW_HS256=false
CORS_ORIGINS=https://<your-admin-demo-domain>.vercel.app

# Optional AI keys (safe to leave blank — demo works without Gemini calls)
GEMINI_API_KEY=<optional-ai-studio-key-1>
GEMINI_API_KEY_2=
GEMINI_API_KEY_3=
GEMINI_API_KEY_4=
GEMINI_API_KEY_5=
GEMINI_API_KEY_6=
GEMINI_QUESTION_GEN_API_KEY=<optional-admin-qgen-key-1>
GEMINI_QUESTION_GEN_API_KEY_2=
GEMINI_QUESTION_GEN_API_KEY_3=
GEMINI_QUESTION_GEN_API_KEY_4=
GEMINI_MODEL=gemini-3.1-flash-lite

# Optional Gmail SMTP OTP (for Add/Delete Admin in Settings)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=<sender-gmail-address>
SMTP_APP_PASSWORD=<16-char-google-app-password>
SMTP_FROM_EMAIL=<sender-gmail-address>
ADMIN_OTP_TTL_SECONDS=600
```

### B. Admin Dashboard — Vercel / Cloudflare Pages
*(Root Directory: `apps/admin` | Build: `npm run build` | Output: `dist`)*

```env
VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1
VITE_SUPABASE_URL=https://ytogxunxzpqofpdlwlbe.supabase.co
VITE_SUPABASE_ANON_KEY=<mumbai-anon-key>
```
> **Never** place `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_*`, or `SMTP_*` in frontend env vars.

### C. Mobile Demo APK — Expo EAS (`preview` profile)
*(Set in Expo EAS Secrets / Environment Variables for project `apps/mobile`)*

```env
EXPO_PUBLIC_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1
EXPO_PUBLIC_SUPABASE_URL=https://ytogxunxzpqofpdlwlbe.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=<mumbai-anon-key>
```

---

## 3. Four-Role Demo Setup Plan *(NOT Created Yet — Requires Approval)*

Create synthetic, clearly labeled demo accounts on Mumbai (`ytogxunxzpqofpdlwlbe`) **only after CP-A/CP-B/CP-C pass**:

| Role | Demo Account Label | Purpose / Journey |
|---|---|---|
| **Admin** | `DEMO-ADMIN` | Overview, Students/Teachers 3-tab CRUD & allocations, Academic Management (CBSE Class 10 seeded), Subject→Chapter→Concept analytics, Settings |
| **Teacher** | `DEMO-TEACHER` | Dashboard, assigned students (`Performance`, `Completion`, `Feedback & PDF`), `DD/MM/YYYY` Attendance, Assessments (`Build` DB blueprint, `Sets`, `Assign`, `Responses`) |
| **Student** | `DEMO-STUDENT` | Home streak/board countdown, Subject-first `Learn` (unlocked published chapters) & `Practice`, Tests, Progress, My Doubts, Notification Centre, Dark Mode |
| **Parent** | `DEMO-PARENT` | Scoped strictly to `DEMO-STUDENT` (overview, progress, attendance, weekly reports, mandatory synthetic WhatsApp phone) |

*(Store demo passwords strictly in a private password manager — never commit or share in public repos.)*

---

## 4. Exact Sequence to Go Live (Approval Gates)

1. **Close CP-A (Read-Only):** Run [phase30d2_cp_a_read_only_preflight.sql](file:///c:/Client/PERC/docs/deployment/phase30d2_cp_a_read_only_preflight.sql) in Mumbai `ytogxunxzpqofpdlwlbe` SQL Editor and return the `cp_a_preflight` JSON.
2. **Approve & Run CP-B (Public Schema):** Apply the `15` canonical public-schema units (`0001`–`0016`, excluding `0003` L9–25) on Mumbai and verify `35` tables / `35/35` RLS / `102` policies / `14/14` PERC functions (`15` total).
3. **Approve & Run CP-C (Storage):** Create private `learning-materials` bucket (`0003` L5–7) and `3` Storage policies (`0005` L21–48, `0014` L456–535).
4. **Deploy Backend (Render):** Push repo (or connect GitHub), create Blueprint from [render.yaml](file:///c:/Client/PERC/render.yaml), configure Render env vars for Mumbai, verify `GET https://<backend>/api/v1/health` returns `{"status":"ok","environment":"staging","service":"PERC API"}`.
5. **Deploy Admin (Vercel / Cloudflare Pages):** Import `apps/admin`, configure `VITE_*` env vars, deploy, add resulting `https://<admin>` origin to Render `CORS_ORIGINS`.
6. **Build Android Demo APK (Expo EAS):** Run `cd apps/mobile && npx eas-cli login && npx eas-cli build --platform android --profile preview` with `EXPO_PUBLIC_*` set to the public backend & Mumbai Supabase. Share the generated APK install link / QR code.
7. **Approve & Seed Synthetic Demo Data:** Create the 4 synthetic demo accounts, seed CBSE Class 10 syllabus & question bank via Admin UI, link parent phone, assign teacher/student, and run the 4-role live smoke checklist.
