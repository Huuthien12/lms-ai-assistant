# UI entrypoint and history

## Verified finding

`lms-dlu-demo/start_lms.bat:174` launches Streamlit with `app.py`. The active top-level path is `app.py:50-52`: import `render_verified_learning`, invoke it, then unconditionally call `st.stop()`. Therefore none of the legacy Streamlit code beginning at `app.py:54` can execute in the current run, including its CSS, login, navigation, cards, document views, chat and placeholder pages. Confidence: **confirmed by source**.

The gate was introduced in Git commit `e4881c3c` (2026-10-11, `feat(ui): complete authenticated course learning flow`), whose diff adds exactly those lines and labels the following code legacy. `verified_learning_ui.py` was subsequently updated in `83e8b6bc`; backend verified identity/learning routes changed later in `063aa511` and `83e8b6bc`.

## Active call path

`app.py:50-52` -> `verified_learning_ui.render_verified_learning` (`:161`) -> identity request `GET /auth/me` -> course selection -> verified `/learning` requests. `main.py:129,210` includes the identity and verified-learning routers. The old UI is not imported as a module; it remains physical source below the unconditional stop.

## Legacy path and risk

Legacy `app.py:356-1754` uses `logged_in`, `user_id`, `selected_course_id`, `chat_messages`, `view_page`, and generic `/courses`, `/moodle/*`, and legacy chat/material routes. Its demo-login branch assigns fixed identity values (`:464-510`) when environment-controlled demo credentials match. This is incompatible by design with verified identity, whose authority derives from a Moodle personal token and backend course scope (`verified_identity_router.py:10-20`).

Other later `st.stop()` calls in the legacy code are branch-local and never reached because of `app.py:52`.

## Answer

The old UI **still exists in the working tree but is inactive**, not deleted. Removing only `st.stop()` is not a safe restoration: both UI paths would execute on the same rerun and their authentication, API, and session models conflict. No source was changed in this audit.
