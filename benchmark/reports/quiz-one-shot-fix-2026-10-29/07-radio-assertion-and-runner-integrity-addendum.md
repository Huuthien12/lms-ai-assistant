# Radio assertion and runner-integrity addendum

## Confirmed radio assertion cause

The authenticated AppTest failed only because it expected raw option IDs (`A` through `D`) as displayed radio values. That expectation is obsolete. `verified_learning_ui.py` intentionally gives `st.radio` option IDs and a `format_func` that displays the learner-readable option text; Streamlit AppTest therefore exposes displayed text in `radio.options`.

The test now verifies all of the following without exposing an answer key:

1. `work_quiz` has no `correct_option_id`.
2. Radio options equal the ordered, display-normalized option texts from the public Quiz response.
3. Selecting the first displayed answer stores that question's option ID in the `quiz_answer_*` key before submission.
4. The existing server-grade assertion remains unchanged.

No production UI change was justified. The UI continues to submit `selected_option_id`, while backend grading uses that ID against the trusted stored Quiz definition.

## Runner-integrity correction

The prior `local-run-20261030-091411-14144178` summary is invalid: its stdout proves one authenticated test failure and one full-module failure despite reporting exit code `0`/PASS.

The runner now writes unique `--junitxml` output per case and records total tests, failures, errors, and skips. A PASS now requires all of:

- completed process exit code `0`;
- readable JUnit XML;
- at least one non-skipped executed test; and
- zero JUnit failures and errors.

JUnit failures/errors force FAIL even if the process reports zero. A missing exit code, or missing JUnit with exit code zero, remains BLOCKED; a missing JUnit with a nonzero process exit is FAIL. Zero collected tests is FAIL. The existing unique run directories, workspace-local pytest temp, redirected logs, timeout, and process-tree cleanup are unchanged.

## Validation this environment

| Check | Result |
|---|---|
| Python syntax: changed UI and integration tests | PASS |
| PowerShell parser | PASS |
| Scoped `git diff --check` | PASS |
| Direct authenticated pytest plus JUnit | BLOCKED — wrapper stopped before stdout, exit code, or XML |
| Five-case and full UI rerun | NOT RUN — requires unrestricted local runner |

No offline GO is justified until an unrestricted PowerShell execution produces matching JUnit, stdout/stderr, and summary evidence.

```powershell
Set-Location D:\DeepTuTor-verified
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```
