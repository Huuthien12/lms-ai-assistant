# Regression results

## Executed

| Check | Result | Evidence |
|---|---|---|
| Python compile for changed fixture | PASS | `python -m py_compile tests/test_verified_learning_integration.py` |
| Valid grounded Quiz contract smoke | PASS | `QuizService.validate_and_parse_quiz` accepted matching A-D/evidence/span payload |
| Runner exit-code smoke (0, 7) | PASS | captured exact integer codes |
| PowerShell parser | PASS | `Parser.ParseFile` returned no errors |
| Active-chapter Quiz pytest after fixture change | BLOCKED | Codex wrapper ended after collection before a result |
| Quiz/Flashcard number-limit AppTest after fixture change | BLOCKED | Codex wrapper ended after test start before a result |
| Full UI suite | NOT RUN | would exceed the same wrapper limit |
| Full Quiz semantic suite | BLOCKED | wrapper ended before a result |

The first active-chapter command initially had a setup-only `WinError 3` because the new report directory had not yet been created; after the directory was created, pytest collected the target but did not complete before the wrapper limit. This is not a Quiz assertion result.

## Historical comparison

The original Phase 3C stdout logs show actual PASS results for Quiz/Flashcard bounds, invalid login, and active-chapter Flashcards, despite their summary's null-exit-code FAIL labels. Its authenticated UI and active-chapter Quiz failures share the malformed fake Quiz payload addressed here. The current number-limit retest could not complete under the wrapper and therefore does not supersede its historical PASS.

## Required local completion command

```powershell
Set-Location D:\DeepTuTor-verified
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```

Results must be taken from the newly created `local-test-runs/<run-id>/summary.json` and `summary.md` rather than historical reports.
