# Final offline regression closure addendum

## Root cause and correction

`st.radio` receives option IDs (`A` through `D`) but uses `format_func=labels.get` to display learner-readable text. The installed Streamlit radio serializer serializes selections by formatted string and deserializes them back to the original option value. Because the radio is inside `st.form`, the AppTest change is intentionally batched until the form submit run.

The authenticated test now uses the first displayed label, does not call `run()` between selection and form submission, and retains the `score_percent == 100` assertion. That score is the end-to-end proof that the submitted displayed label was translated to the trusted option ID and graded server-side.

No production UI, backend validation, grading, or session code changed.

## Runner integrity

The Phase 3C runner's JUnit gate remains in place: a result is PASS only when exit code is zero, JUnit is readable, at least one non-skipped test executed, and JUnit failures/errors are zero. The prior run's exit-code/PASS contradiction is therefore rejected by the new classifier.

## Validation status

| Check | Result |
|---|---|
| Focused authenticated AppTest after form-interaction correction | BLOCKED — Codex wrapper stopped after test start; no exit code or JUnit XML was produced |
| Five individual cases | NOT RUN — must follow focused PASS in unrestricted runner |
| Full UI module | NOT RUN — must follow individual gate in unrestricted runner |
| Python syntax | PASS |
| PowerShell parser | PASS |
| Scoped diff whitespace check | PASS |
| Protected `app.py:50-52` | PASS |

## Required unrestricted command

```powershell
Set-Location D:\DeepTuTor-verified
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```

Read the generated per-case JUnit XML and `summary.json` from the new `local-test-runs/<run-id>` directory. Offline GO remains pending until all required JUnit results have zero failures, errors, and skips.
