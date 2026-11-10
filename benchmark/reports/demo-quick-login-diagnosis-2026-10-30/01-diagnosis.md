# Demo quick-login diagnosis — 2026-10-30

## Root cause

The message **“Chưa cấu hình cho deployment này.”** is rendered by `lms-dlu-demo/verified_learning_ui.py` when `configured_accounts()` returns an empty list. `configured_accounts()` returns an empty list before inspecting any secret file unless `DEMO_QUICK_LOGIN_ENABLED` is one of `1`, `true`, or `yes`.

Read-only environment metadata shows `DEMO_QUICK_LOGIN_ENABLED` is unset in the current Process, User, and Machine scopes. This is the verified cause of the empty demo-account selector.

## Account contract

`lms-dlu-demo/demo_quick_login.py` defines the default aliases and labels:

| Alias | Label | Blob file |
|---|---|---|
| `student-a` | Sinh viên A | `student-a.dpapi` |
| `student-b` | Sinh viên B | `student-b.dpapi` |
| `teacher-l` | Giảng viên L | `teacher-l.dpapi` |

Optional `DEMO_QUICK_LOGIN_ACCOUNTS` changes alias/label/file metadata only. `DEMO_DPAPI_SECRET_DIR` optionally overrides the storage root. Without that override, the expected root for the process is `%LOCALAPPDATA%\DeepTutor\demo-accounts`.

When an account is chosen, `load_account_token()` requires an exact file under that root and calls the existing noninteractive PowerShell DPAPI loader. Missing/undecryptable data fail closed as `DemoSecretUnavailable`; no source token, frontend token, or mock authentication is involved.

## Existing configuration evidence

The real current-user default root `C:\Users\sorik\AppData\Local\DeepTutor\demo-accounts` exists. Read-only metadata found all three expected DPAPI filenames, each non-empty, and confirmed ACL inheritance is disabled. Blob contents were not read or decrypted.

The Codex sandbox process has a redirected `%LOCALAPPDATA%`, so it does not see that real profile root by default. This does not establish that the normal operator-launched Streamlit process lacks the blobs.

Historical reports from 2026-10-28 and 2026-10-29 record the same three protected blobs and the same explicit feature gate. The earlier working deployment therefore most likely had `DEMO_QUICK_LOGIN_ENABLED=true` supplied to its Streamlit process. No evidence supports lost files or a changed alias contract.

## Launcher impact

The current `start_lms.bat` neither sets nor clears `DEMO_QUICK_LOGIN_ENABLED`, `DEMO_QUICK_LOGIN_ACCOUNTS`, or `DEMO_DPAPI_SECRET_DIR`. `setlocal` preserves inherited environment variables for child FastAPI/Streamlit processes. Consequently it does not itself disable quick login; it also does not load a `.env` file, so a flag stored only there is not automatically imported by the batch file.

## Safe recovery

On the same Windows user account that owns the DPAPI blobs, set the feature gate for the launcher process, without touching credentials:

```powershell
$env:DEMO_QUICK_LOGIN_ENABLED = 'true'
Set-Location D:\DeepTuTor-verified\lms-dlu-demo
.\start_lms.bat groq
```

For persistence, the operator may set the same non-secret boolean in that Windows user’s environment and reopen the terminal. Do not set `DEMO_DPAPI_SECRET_DIR` unless intentionally using another current-user-owned root.

If a selected alias then shows the UI warning “Chưa cấu hình”, the next safe diagnosis is a status-only load attempt in the normal operator process; do not print its return value. If the blobs are genuinely unavailable, use the existing `provision_demo_accounts.ps1` under the intended Windows account. It prompts for each Moodle token as a secure string, writes only DPAPI ciphertext, preserves existing blobs unless `-Force` is explicitly supplied, and applies restrictive ACLs.

## Required changes

No production authentication, Moodle account, database, or source-code change is required. The immediate required change is to supply `DEMO_QUICK_LOGIN_ENABLED=true` to the Streamlit launcher process.
