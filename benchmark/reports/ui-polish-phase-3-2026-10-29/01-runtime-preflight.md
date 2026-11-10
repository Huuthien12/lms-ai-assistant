# Runtime preflight

## Observed environment

- Python: `3.11.9`; pytest: `9.1.1`; Streamlit: `1.66.0`.
- FastAPI/httpx import paths are available to the existing passing UI suite; no dependency was installed or upgraded.
- Streamlit import is slow in this environment: a five-second faulthandler snapshot was inside Streamlit/Starlette import, then import completed within the bounded command at about ten seconds.
- No listener was observed on local ports `8001`, `8502`, or `8088`.
- No authorization to start FastAPI, Streamlit, Moodle, Docker, or the launcher was supplied. Runtime verification is therefore **BLOCKED — APPROVAL REQUIRED**.

## Initial worktree

The worktree was already extensively dirty (application files, tests, reports, and untracked artifacts). It was preserved. Phase 3 made no production-code change. SHA-256 at the end of verification: `app.py` `457EF63943799434D322EEDC5A342AF21100E6AF5653F18AA5C75F9F969670A7`; `verified_learning_ui.py` `EFAE4DACB3C04743C53E7746369DFAC7A25387AC678181E57DD8B9C296F0980E`; `ui/components.py` `2A9F992EEA9ECBFFD951CE7322736A1EE1F4DA9DDF9E389C10B3393CD6FCD7CC`; `ui/theme.py` `57ED7248CE20E58D6762F6F8E29049481E96E020D45836DC23C80F7F3084A2F8`.

The verified entrypoint remains `app.py:50-52`: `render_verified_learning(FASTAPI_URL)` followed by `st.stop()`.
