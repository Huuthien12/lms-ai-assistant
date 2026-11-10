# Local test runner

`benchmark/scripts/run_phase3c_verification.ps1` is a standalone Windows PowerShell handoff runner. It uses the existing `lms-dlu-demo/venv/Scripts/python.exe`, executes every required node sequentially, writes each case's stdout/stderr to a unique workspace-local run directory, captures exit code, writes JSON plus Markdown summaries, and continues after independent failures.

It uses workspace-local pytest `--basetemp` paths to avoid the system-temp Ledger V2 permission issue. Default timeout is 180 seconds per case. If its launched pytest process times out, the result is `BLOCKED`, exit code is absent, and the script exits non-zero. It never labels a timeout as PASS.

Run in an unrestricted PowerShell terminal from the repository root:

```powershell
& .\benchmark\scripts\run_phase3c_verification.ps1
```

To include the complete relevant UI suite after individual cases:

```powershell
& .\benchmark\scripts\run_phase3c_verification.ps1 -IncludeFullUiSuite -TimeoutSeconds 180
```

Expected artifacts are under `benchmark/reports/ui-polish-phase-3c-2026-10-29/local-test-runs/<unique-run-id>/`: five or six stdout/stderr pairs, `summary.json`, and `summary.md`. PASS requires completed exit code `0`; FAIL is a non-zero completed exit code; BLOCKED is timeout/startup failure; no missing exit code is interpreted as PASS.
