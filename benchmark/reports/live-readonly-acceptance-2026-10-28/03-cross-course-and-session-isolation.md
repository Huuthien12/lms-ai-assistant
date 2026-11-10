# 03. Cross-course and session isolation

Git HEAD: `e14a45a471b317ce998d44a7833982764e7ea353`. Execution environment: FastAPI/Streamlit not running; Moodle unavailable.

| Testcase | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence |
|---|---|---|---|---|---|---|
| LMS-06 / AUTH-02 | authenticated student and a known out-of-scope course/document | issue backend request | backend HTTP 403 before retrieval | no backend or Moodle service available | **BLOCKED** | `tests/deeptutor_integration/test_moodle_trust.py`; `tests/test_runtime_query_authorization.py` are offline-only evidence |
| LMS-10 | authenticated session with INT1339 then INT2001 | switch course | prior course context absent; B scope only | no live session | **BLOCKED** | `lms-dlu-demo/verified_learning_ui.py` |
| SEC-01 | A and B profiles plus running UI | switch account A→B | session/history/context cleared | no live session | **BLOCKED** | `clear_verified_session` implementation |

The known backend tests remain useful regression evidence but are not an acceptance PASS. The required live evidence is sanitized HTTP status plus course/resource identifiers only; no frontend-only hiding may substitute for backend denial.
