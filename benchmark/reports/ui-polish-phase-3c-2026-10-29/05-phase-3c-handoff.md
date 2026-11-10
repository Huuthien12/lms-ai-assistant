# Phase 3C handoff

Preparation is complete; no production Python, test, backend, or runtime file changed.

1. In unrestricted Windows PowerShell, from `D:\DeepTuTor-verified`, run:

   ```powershell
   & .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180
   ```

2. Return the generated `summary.json`, `summary.md`, and case logs from `benchmark/reports/ui-polish-phase-3c-2026-10-29/local-test-runs/<run-id>/`.
3. Treat completed exit code 0 as PASS, completed non-zero as FAIL, and timeout/missing exit code as BLOCKED. Do not infer PASS from partial log text.
4. Obtain explicit operator authorization before starting any runtime. The approval must cover isolated test data, startup schema effects, authorized test identities, allowed read-only observations, screenshot capture, and shutdown of only processes started for the run.
5. Follow `03-live-ui-checklist.md` and `04-evidence-collection-guide.md` for runtime evidence.

Full GO still requires all five individual long tests to complete, an approved runtime login/course-switch/Documents observation, and sanitized desktop/narrow screenshot evidence. Phase 4 remains out of scope.
