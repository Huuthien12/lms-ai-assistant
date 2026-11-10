# Runner exit-code fix

## Historical defect

The historical Phase 3C summary displayed `n/a` for every completed child process and formatted the reason as `pytest exited with code .`; it consequently labeled every case FAIL.

## Correction

`run_phase3c_verification.ps1` now calls `WaitForExit()`, refreshes the process, and assigns `[int]$process.ExitCode` only after `HasExited` is true. It explicitly leaves missing exit code as BLOCKED. Redirected stdout/stderr are allowed to flush through process completion.

On timeout, `taskkill /PID <pid> /T /F` targets only the process tree launched by the runner, followed by a bounded five-second cleanup confirmation wait.

## Smoke result

Using the existing project interpreter and the same completion/capture sequence:

| Expected child exit code | Captured | Result |
|---:|---:|---|
| 0 | 0 | PASS |
| 7 | 7 | PASS |

The PowerShell parser check also passed.
