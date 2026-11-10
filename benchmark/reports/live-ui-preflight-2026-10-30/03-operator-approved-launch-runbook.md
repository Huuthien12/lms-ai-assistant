# Operator-approved launch runbook

These commands are **examples only**. They require explicit operator approval after all referenced variables point to the isolated environment. Do not run `start_lms.bat`.

## 1. Moodle and MariaDB (mutable; isolated only)

```powershell
Set-Location D:\DeepTuTor-verified
docker compose --env-file .\.moodle.env -f .\docker\moodle\compose.yml up -d
```

The operator must supply a dedicated `.moodle.env`; it is absent in the current checkout. This command creates or reuses named Moodle/MariaDB volumes and is not read-only.

## 2. FastAPI (mutates schema; isolated DB only)

```powershell
Set-Location D:\DeepTuTor-verified\lms-dlu-demo
# In this terminal only, set isolated LMS_DB_SERVER, LMS_DB_NAME, MOODLE_BASE_URL,
# non-production Moodle capability/discovery values, and non-cloud provider settings.
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Do not set `LEARNING_GENERATION_PROVIDER=groq` or `DEMO_CHAT_PROVIDER=groq` for this visual pass. Do not visit or operate Tutor, Quiz, Flashcard, sync, or delete controls.

## 3. Streamlit (after FastAPI readiness)

```powershell
Set-Location D:\DeepTuTor-verified\lms-dlu-demo
$env:LMS_FASTAPI_URL = 'http://127.0.0.1:8001'
.\venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true
```

Use only `http://127.0.0.1:8502`. Keep both terminals visible to the operator and stop them manually after evidence capture. No command here is authorized by this report alone.
