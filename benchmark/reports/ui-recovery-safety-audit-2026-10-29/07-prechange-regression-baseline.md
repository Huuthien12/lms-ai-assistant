# Pre-change regression baseline

This is historical/source evidence, not a new test execution. No tests were run because the requested audit forbids potentially stateful actions.

| Group | Existing evidence | Baseline | Required post-UI test |
|---|---|---|---|
| Moodle trust | `tests/deeptutor_integration/test_moodle_trust.py` | 19 focused PASS historically | token identity/course/resource denial |
| Course isolation | `test_runtime_query_authorization.py` | offline PASS; live BLOCKED | forged/out-of-course request receives backend 403 |
| Normalization | DocumentNormalizer suite | 9 PASS + 3 subtests | no UI-triggered sync unless approved |
| Publication/retrieval | verified publication tests | source evidence; live vector BLOCKED | active-manifest retrieval metadata-only |
| AI Tutor | verified chat/UI tests | implemented; E2E not verified | authorized answer/citation + 403 denial |
| Quiz | verified learning/UI tests | structural/ownership/duplicate controls | generate -> attempt -> submit -> review, rerun/double click |
| Flashcards | verified learning/UI tests | persistence/review code; mixed live history | create -> reload -> review -> progress |
| Navigation/session | `test_verified_learning_ui.py` | UI group historical 29 PASS + 3 setup errors | A->B logout/login and course A->B wipe |
| Loading/empty/error | source/UI tests partial | not live accepted | disabled/timeout/empty/403 screenshots |

Prior reports state 51 focused offline regressions PASS, a Windows symlink case deselected, and benchmark validator 30 artifacts PASS. Raw six-request Quiz logs are unavailable and must remain labelled historical. Live Moodle/FastAPI/Streamlit remains BLOCKED because services were down; provider-backed generation/persistence needs explicit approval.
