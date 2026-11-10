# Authentication, session and isolation risk

## Confirmed authority boundary

The verified UI keeps the token in `VerifiedSession` (`verified_learning_ui.py:15-18`) and validates it through `/auth/me` (`:191-203`). The router obtains identity/courses from the backend authorizer (`verified_identity_router.py:10-20`), not a client-submitted user or course ID. `learning_access.py:1-24` explicitly rejects client role/header authority and converts out-of-scope access into 403.

Quick-login is optional (`demo_quick_login.py:26-41`), reads a current-user DPAPI blob without logging (`:44-65`), and should never be copied into visual restoration. No token or DPAPI blob was accessed in this audit.

| Risk | Evidence | Control to preserve |
|---|---|---|
| Account switch leaks context | `clear_verified_session:21-22` deletes whole session | keep logout/account-switch wipe atomic; live A/B test pending |
| Course switch leaks work state | UI `:218-224` removes `work_`, `quiz_answer_`, `card_review_` keys | keep exact clear-before-render behavior |
| UI trusts course ID | verified routes call `access.scope` (`verified_learning_router.py:237-262`) | never substitute frontend filtering for backend authorization |
| Old identity bypass | legacy `app.py:464-510` assigns fixed user IDs | do not restore handler |
| Legacy internal/Moodle calls | `app.py:247-352`, `:754`, `:1189` | do not wire into new shell without a verified route review |

Critical protected verified keys: `verified_session`, `verified_course`, `work_scope`, `work_messages`, `work_quiz`, `work_attempt`, `work_grade`, `work_review`, `work_review_ids`, `quiz_answer_*`, `card_review_*`, `moodle_login_token`, and login error/status keys. Legacy keys must not coexist as authority (`logged_in`, `user_role`, `user_id`, `selected_course_id`, `chat_course_id`, `view_page`, `workspace_tab`).

Historical evidence: offline course isolation passed; live Moodle/FastAPI/Streamlit A/B/L acceptance remains BLOCKED (`live-readonly-acceptance-2026-10-28/03-cross-course-and-session-isolation.md`).
