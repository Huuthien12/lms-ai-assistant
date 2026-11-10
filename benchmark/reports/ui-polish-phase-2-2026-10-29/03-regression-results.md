# Regression results

| Check | Result | Classification |
|---|---|---|
| Compile three touched frontend modules | PASS | PASS |
| `git diff --check` for touched frontend modules | PASS | PASS |
| Data-only document renderer smoke check with resource/publication payload | PASS | PASS |
| `pytest tests/test_verified_learning_ui.py -k 'not authenticated_streamlit and not quiz_and_flashcard_number and not invalid_login' -q` | 13 passed, 3 deselected | PASS |
| Full Streamlit AppTest with workspace-local pytest temp | did not complete within this environment's command window | BLOCKED |
| Active-chapter integration test with workspace-local pytest temp | did not complete within this environment's command window | BLOCKED |
| Moodle/FastAPI/Streamlit live UI | not started by request | NOT RUN / LIVE UI NOT VERIFIED |

The selected 13 tests include client fail-closed behavior, credential representation, error mapping, citation shaping, progress formatting, and UI control bounds. The three deselected tests require the long-running Streamlit fixture path. No cloud provider, Moodle runtime, Docker, sync, re-index, or operational data path was invoked.
