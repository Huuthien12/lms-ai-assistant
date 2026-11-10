# Session and backend invariants

The Phase 1 helper receives `courses` after `client.identity()` succeeds (`verified_learning_ui.py:207-216`). It only emits escaped HTML/Streamlit layout. It does not write `st.session_state`, make HTTP calls, choose a course, or change a capability.

Protected behavior remains in place:

| Invariant | Existing source retained |
|---|---|
| complete logout/account wipe | `clear_verified_session`, `verified_learning_ui.py:21-22` |
| Moodle token/identity verification | `:191-203`, `:207-211` |
| allowed course selection | `:217-219` |
| course-switch work-state cleanup | `:220-224` |
| verified session | `verified_session` remains unchanged |
| Tutor state | `work_messages` remains unchanged |
| Quiz state | `work_quiz`, `work_attempt`, `work_grade`, `work_review`, `quiz_answer_*` remain unchanged |
| Flashcard state | `work_review_ids`, `card_review_*` remain unchanged |

No request/response path was edited. Existing backend authorization continues to own the course list and capability value; dashboard display cannot substitute for backend scope checks.
