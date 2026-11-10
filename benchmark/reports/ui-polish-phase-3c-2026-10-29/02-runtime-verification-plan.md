# Runtime verification plan

## Authorization status

**BLOCKED — APPROVAL REQUIRED.** No service was started. `start_lms.bat` is not a read-only Documents command: it checks Groq/Ollama and starts FastAPI plus Streamlit. FastAPI startup includes router schema initialization (`verified_learning_router.py:234-235`; `quiz_lifecycle.py:216-218`), which may write database schema state.

## Minimum services for real Documents UI

| Service | Command observed | Port | Dependencies / risk | Read-only scope |
|---|---|---:|---|---|
| Moodle | Docker-managed; no approved command established | 8088 | MariaDB, Moodle data, personal-token identity | `/auth/me`-driven identity and authorized resource discovery only |
| FastAPI | `lms-dlu-demo/venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001` from `lms-dlu-demo` | 8001 | Moodle reachability; startup schema initialization; configured runtime services | `/auth/me`, Documents GET only; no POST/DELETE |
| Streamlit | `lms-dlu-demo/venv/Scripts/python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true` from `lms-dlu-demo` | 8502 | FastAPI 8001; approved browser | login, course selection, Documents observation only |

Do not use the standard launcher until an operator explicitly approves its Groq/Ollama checks and its startup effects. Required test credentials must be provisioned, non-production, and supplied/entered by the owner; neither tokens nor DPAPI blobs should be printed, copied, or entered by Codex.

Approved runtime plan required before execution: name the isolated Moodle/data environment, authorize schema/startup effects, supply the operator-owned identity workflow, restrict requests to read-only GET/login observations, and identify process IDs to stop. Shutdown only processes started for the approved run (for example, their owned uvicorn/Streamlit terminal processes); do not stop shared Moodle/Docker services.
