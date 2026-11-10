# Completed AppTest results

## Exact node IDs

- `tests/test_verified_learning_ui.py::test_authenticated_streamlit_chat_quiz_grade_progress_and_logout`
- `tests/test_verified_learning_ui.py::test_quiz_and_flashcard_number_inputs_stay_within_limits`
- `tests/test_verified_learning_ui.py::test_invalid_login_has_no_course_or_authenticated_session`

These are the three tests excluded by the safe subset expression. Each has an AppTest-dependent `ui` fixture.

## Execution evidence

Workspace-local command attempted for the invalid-login case:

```text
python -B -m pytest tests/test_verified_learning_ui.py::test_invalid_login_has_no_course_or_authenticated_session --basetemp D:\DeepTuTor-verified\.phase3b-invalid-login-pytest -vv
```

It collected one test and started it; no assertion result or pytest completion summary occurred before the command wrapper's ~30-second limit. The authenticated AppTest had the same prior behavior. It is classified **BLOCKED — execution environment**, not PASS or FAIL.

The quiz/Flashcard count test was not retried separately because it shares the same AppTest fixture and there is no compliant durable runner in this environment. It remains **NOT RUN / BLOCKED by the same runner limit**.

No test source, fixture, assertion, timeout policy, or production code was changed. No durable process/log with a trustworthy exit code can be produced under this wrapper; prior transient test output is summarized rather than treated as final evidence.
