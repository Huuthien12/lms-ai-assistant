# Regression gate

| Check | Exact command / method | Result |
|---|---|---|
| Offline UI subset | `lms-dlu-demo\\venv\\Scripts\\python.exe -m pytest tests/test_verified_learning_ui.py -k "not authenticated_streamlit and not quiz_and_flashcard_number and not invalid_login" -q` | **PASS** — 13 passed, 3 deselected, 1 unrelated deprecation warning. |
| Frontend syntax | Python `compile()` for `verified_learning_ui.py`, `ui/components.py`, `ui/theme.py` | **PASS** |
| Diff whitespace | `git diff --check --` the three frontend files | **PASS** |
| Renderer smoke | Header/ACTIVE/optional metadata/resource-only payloads | **PASS** |
| Individual AppTest cases | workspace-local `--basetemp`, bounded command | **BLOCKED** — command cap after test start |
| Active-chapter integration | workspace-local `--basetemp`, bounded command | **BLOCKED** — command cap after first parameter starts |
| Approved local runtime/UI screenshot | passive ports checked; none listening | **NOT RUN** |

No FAIL was observed. BLOCKED checks are not counted as PASS.
