# Test fixture diagnostics

## Previously blocked checks

| Check | Reproduction / observation | Result |
|---|---|---|
| System-temp fixture | `pytest ... --basetemp <system temp>` | Earlier `WinError 5` at `MoodleIngestionLedgerV2._write`, `temporary.replace(self.path)`. |
| Workspace-temp fixture | `pytest ... --basetemp D:\\DeepTuTor-verified\\.phase3-...` | Ledger/runtime files were created; the permission failure was avoided. |
| Individual invalid-login AppTest | `pytest tests/test_verified_learning_ui.py::test_invalid_login_has_no_course_or_authenticated_session --basetemp <workspace path> -vv` | Collected and began execution, but exceeded the environment's 30-second command cap with no assertion result. |
| Active-chapter integration test | `pytest tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter --basetemp <workspace path> -vv` | Collected two parameters and began `quizzes`; exceeded the same cap with no assertion result. |

## Diagnosis

The `WinError 5` is a temporary-storage permission issue, not evidence that Ledger V2 atomic writes are defective: workspace-local storage permits fixture files to be created. The remaining blocker is execution duration under this environment's hard 30-second command cap. Streamlit's observed ~10-second import cost consumes a material portion of that window. No test assertion failure, dependency absence, or Phase 2 regression was observed before termination.

No production ledger code, assertion, skip marker, dependency, or test expectation was changed. Remaining blocker: run the exact individual tests in an approved environment with a process timeout above 30 seconds and retain their actual pytest result.
