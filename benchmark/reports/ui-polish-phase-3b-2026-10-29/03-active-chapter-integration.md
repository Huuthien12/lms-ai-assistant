# Active-chapter integration

## Exact node IDs

- `tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter[quizzes]`
- `tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter[flashcards]`

The test reads the authorized ACTIVE document through `GET /learning/courses/INT1339/documents`, uses its returned `document_id` as `chapter_id`, and verifies that a non-active chapter is rejected with `422 invalid_chapter` before retrieval/provider generation.

## Execution result

Workspace-local attempt:

```text
python -m pytest tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter --basetemp D:\DeepTuTor-verified\.phase3-active-chapter-pytest -vv
```

Pytest collected two parameters and started `[quizzes]`, but no assertion result or completed exit status was available before the 30-second wrapper ended. Both parameters are **BLOCKED — execution environment**. This is not a test failure and not evidence of an authorization regression.

Static evidence remains unchanged: the backend returns only `publications.documents(scope)`, and chapter validation rejects any `document_id` outside ACTIVE records. Completion in a runner with a timeout above 30 seconds is required for runtime test evidence.
