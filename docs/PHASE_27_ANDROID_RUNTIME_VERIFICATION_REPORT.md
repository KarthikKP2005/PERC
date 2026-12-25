# PERC — Phase 27: Android Runtime & End-to-End Cross-Role Verification Report

**Date:** 2026-12-22  
**Repository:** `C:\Client\PERC`  
**Target Device:** `Pixel_7` Android Emulator (`emulator-5554`)  
**Final Decision:** **PASS WITH LIMITATIONS — SPECIFIC SCENARIOS NOT VERIFIED**

*Explicit Confirmation: No migration `0014`, no new migrations, no live Supabase writes/deletions, no Gemini calls, no secret exposure, and no git commits/pushes/deploys were performed. Existing host port `8000` backend process was not killed.*

---

## 1. Environment & Runtime Baseline

| Component | Observed Status |
|---|---|
| `adb devices -l` | `emulator-5554` **online** (`product:sdk_gphone64_x86_64`, `model:sdk_gphone64_x86_64`, `device:emu64xa`) |
| Available AVDs | `Pixel_7` |
| Android OS / API Level | **Android 17** (`ro.build.version.sdk = 37`) |
| Expo Go (`host.exp.exponent`) | **Installed** on `emulator-5554` |
| Mobile `.env` `EXPO_PUBLIC_API_BASE_URL` | `http://10.0.2.2:8000/api/v1` (correct emulator loopback) |
| Mobile `.env` `EXPO_PUBLIC_SUPABASE_URL` | `https://ldxswkcqmxomyifqnwyl.supabase.co` |
| Admin `.env` `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` |
| Host Backend (`127.0.0.1:8000/api/v1/health`) | **Running** — returned `{"status":"ok","environment":"development","service":"PERC API"}` in **`271 ms`** *(existing process left untouched)* |
| Expo Metro (`8081`) / Admin Vite (`5173`/`5174`) | Not running during baseline check |
| Baseline Logcat (`AndroidRuntime:E`, `ReactNativeJS:E`) | **0 errors** |

---

## 2. Scenario Verification Matrix

| Scenario | Verification Mode | Result | Notes |
|---|---|---|---|
| **A. Emulator boot, Expo Go installed, baseline Logcat** | Live `adb` | **PASS** | `emulator-5554` online, Android 17 (SDK 37), Expo Go installed, 0 error logs |
| **A. Host backend `/api/v1/health`** | Live local HTTP | **PASS** | HTTP 200 `status: ok` in `271 ms` |
| **A. Emulator → `10.0.2.2:8000` raw probe** | Live `adb shell` | **NOT VERIFIED** | `curl` not present in emulator `/system/bin/sh`; `toybox nc 10.0.2.2 8000` exited with empty body (`720 ms`, likely `nc` EOF/Windows binding quirk — verify via Expo Go app load) |
| **B. Student manual submit, timer submit, duplicate tap, network retry, background/resume, historical review** | Live Android UI | **NOT VERIFIED** | Not interactively executed in Expo Go to avoid credentialed live login / creating live Supabase attempts per Phase 27 safety boundaries |
| **B. Student submit logic, duplicate `409`, `submittingRef`, `initialReview`, `ErrorBoundary`** | Automated (`pytest` + `tsc` + Expo bundle) | **PASS** | Covered by `test_phase23b_runtime_stability.py` and Phase 23B/23B.1 mobile guards |
| **C. Teacher pending-grading queue (`test_id=None`), rubric grading, mastery recalc, `403` isolation** | Automated (`pytest`) | **PASS** | Verified end-to-end in `test_phase26_functional_gaps.py` |
| **C. Teacher live mobile UI grading** | Live Android UI | **NOT VERIFIED** | Not interactively executed without live test session |
| **D. Parent multi-child API isolation & `403` denial** | Automated (`pytest`) | **PASS** | Verified in `test_phase26_functional_gaps.py` (2 linked children allowed, 3rd unrelated returns `403`) |
| **D. Parent live mobile multi-child tab switching UI** | Live Android UI | **NOT VERIFIED** | Code compiled cleanly (`tsc` + Expo export); not interactively tapped on emulator |
| **E. Admin subjective question creation, test assembly, Settings page** | Automated (`pytest` + Vite build) | **PASS** | `test_phase26_functional_gaps.py` + `tsc -b && vite build` passed |
| **E. Admin live web browser click-through** | Live Browser UI | **NOT VERIFIED** | Vite dev server not running |
| **F. Logcat `AndroidRuntime` / `ReactNativeJS` error check** | Live `adb logcat` | **PASS (baseline)** | 0 errors captured in baseline/post-probe Logcat |

---

## 3. Root Causes, Fixes & Latency Notes

- **No new code defects were discovered during Phase 27**, so no code edits were required.
- **Latency Measurements (clearly separated):**
  - **Local host HTTP (`/api/v1/health`):** **`271 ms`** (real local TCP/HTTP round trip).
  - **ADB shell wrapper (`toybox nc`):** **`720 ms`** (empty body; raw TCP/EOF issue, not a valid HTTP timing).
  - **In-memory SQLite (`pytest`):** All **41** tests completed in **`32.20 s`** (CPU-only, **not** Supabase network RTT).
  - **Live Supabase RTT:** Not measured in Phase 27 to avoid live writes/synthetic student traffic.

---

## 4. Automated Test & Build Results

| Check | Command | Result |
|---|---|---|
| **Backend `pytest` suite (Phases 1–26)** | `.\.venv\Scripts\pytest.exe -v` | **41 passed, 0 failed** (`32.20s`, 5 benign warnings) |
| **Admin TypeScript & production build** | `npx tsc -b; npm run build` | **Passed** (`1638 modules`, `508.81 kB` JS bundle, `10.39s`) |
| **Mobile TypeScript check** | `npm run typecheck` | **Passed** (`0` errors) |
| **Expo Android export (`dist`)** | `$env:EXPO_NO_TELEMETRY='1'; npx expo export --platform android` | **Passed** (`2728 modules`, `5.81 MB` `.hbc`, `11.8s`) |

---

## 5. Remaining Limitations & Recommended Manual Check

To close the remaining **NOT VERIFIED** interactive UI rows:
1. Start Metro (`npx expo start` in `apps/mobile`) and press `a` to open PERC in Expo Go on `emulator-5554` (keeping the existing host backend running on `0.0.0.0:8000`).
2. Tap through Student manual submit + timer submit + back navigation + Teacher pending grading queue + Parent child switcher while running `adb -s emulator-5554 logcat -s AndroidRuntime:E ReactNativeJS:E`.
3. Note: If `10.0.2.2:8000` is blocked by Windows Firewall on your host, verify the existing backend process is bound to `0.0.0.0:8000` (not `127.0.0.1:8000`).

---

## 6. Final Decision

**PASS WITH LIMITATIONS — SPECIFIC SCENARIOS NOT VERIFIED**

*All 41 backend tests, Admin build, Mobile typecheck, Expo Android export, emulator online status, host backend health, and Logcat error baseline pass. Interactive credentialed UI flows on `emulator-5554` are honestly marked `NOT VERIFIED` because no live test login/write session was executed.*
