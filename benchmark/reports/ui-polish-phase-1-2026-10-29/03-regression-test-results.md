# Regression test results

## Test selected

`tests/test_verified_learning_ui.py` is the narrowest existing offline UI coverage. It uses an in-process backend fixture and Streamlit `AppTest`; it does not call Moodle, Groq, or a cloud provider. It was run with its pytest base temporary directory under the system temporary location.

| Command | Result | Classification |
|---|---|---|
| `lms-dlu-demo\\venv\\Scripts\\python.exe -m pytest tests/test_verified_learning_ui.py --basetemp <system-temp> -q` | 13 passed, 3 setup errors | PARTIAL PASS / BLOCKED |
| `git diff --check -- lms-dlu-demo/verified_learning_ui.py lms-dlu-demo/ui/theme.py lms-dlu-demo/ui/components.py` | no output | PASS |

The 3 errors happened before the affected UI tests began: the test fixture attempted an atomic Ledger V2 file replacement in the sandbox temporary directory and Windows returned `PermissionError [WinError 5]`. This matches the previously documented Windows sandbox atomic-rename limitation, so it is **BLOCKED**, not attributed to the Phase 1 UI change.

The 13 passing checks include pure presentation helpers, credential representation, safe error handling, source/citation shaping, progress labels, count bounds, and client fail-closed behavior. The end-to-end authenticated UI flow, count-input flow, and invalid-login flow were blocked at fixture setup in this environment.

No live UI, Moodle, FastAPI, provider, synchronization, re-indexing, or stateful production test was run.
