# P5 regression root cause and fix — 2026-10-30

## Root cause

All three failures were caused by an outdated deterministic Quiz-provider fixture in `tests/test_verified_learning_integration.py`, not a production retrieval, authorization, ACTIVE-publication, persistence, grading, or grounding defect.

The fixture correctly copied each current `quiz_candidates[i]` literal into option `A`, retained exact `evidence_id` and `answer_span_id`, supplied four A–D options, and selected `A`. Its question text, however, was the legacy cloze form `Complete the missing text ...`. The current evidence-first generator contract deliberately requires a natural learner-facing question and rejects a cloze-prefix/blank form. This produces semantic validation rejection before persistence.

## Failure evidence

| Test | Pre-fix observable result | Sanitized category |
|---|---|---|
| `test_three_question_review_is_mapped_by_question_id` | Quiz POST returned 422; test then raised `KeyError: quiz_id` | `QUIZ_GROUNDING_FAILED` (the router's mapped public category for the fixture's `cloze_mismatch`; the old JUnit did not retain the body) |
| `test_review_can_request_only_unavailable_question_without_reordering` | Quiz POST returned 422; test then raised `KeyError: quiz_id` | `QUIZ_GROUNDING_FAILED` (the router's mapped public category for the fixture's `cloze_mismatch`; the old JUnit did not retain the body) |
| `test_learning_update_delete_never_sends_old_context_to_provider[quizzes]` | Quiz POST returned 422 instead of 200 | same outdated legacy-cloze fixture contract |

The fixture derives each candidate from the provider prompt at request time. After publication replacement it therefore uses the new authorized candidate, not retired content. The 422 was caused by the question presentation contract, not stale retrieval. The existing Flashcard parameter passed, further confirming the replacement context path remains valid.

## Exact fix

This corrective slice changes only `tests/test_verified_learning_integration.py`:

- The deterministic fake now emits a natural Vietnamese question rather than the prohibited legacy cloze-prefix question.
- Each affected Quiz POST now asserts HTTP 200 and reports only the sanitized `detail.code` on failure before reading `quiz_id`.
- The two three-question tests assert that exactly three public questions were created.

The fake still binds every question to the current prompt candidate and copies `text`, `evidence_id`, and `answer_span_id` exactly. No production validator, persistence path, authorization boundary, answer key, or grading behavior changed.

## Security and grounding preservation

The fix does not relax `answer_span_mismatch`, candidate binding, source authorization, ACTIVE publication checks, or persistence safeguards. An invalid model response still returns a 422 and produces no quiz artifact. Public quiz responses still exclude correct answers.

## Validation

| Check | Status |
|---|---|
| Python syntax for changed fixture | PASS |
| `git diff --check` for fixture | PASS |
| Focused three-test pytest with new JUnit | INCOMPLETE: the restricted executor ended after 30 seconds without an exit code or creating `focused-three-fix.junit.xml`. |
| Full P5 JUnit rerun | NOT RUN after fix |

Run this exact command from unrestricted Windows PowerShell at `D:\DeepTuTor-verified`:

```powershell
$report = Resolve-Path .\benchmark\reports\p5-final-release-2026-10-30\regression
$temp = Join-Path $report 'pytest-temp-focused-fix-windows'
New-Item -ItemType Directory -Force -Path $temp | Out-Null
$env:TEMP = $temp
$env:TMP = $temp
& .\lms-dlu-demo\venv\Scripts\python.exe -m pytest `
  'tests/test_verified_learning_integration.py::test_three_question_review_is_mapped_by_question_id' `
  'tests/test_verified_learning_integration.py::test_review_can_request_only_unavailable_question_without_reordering' `
  'tests/test_verified_learning_integration.py::test_learning_update_delete_never_sends_old_context_to_provider[quizzes]' `
  --basetemp $temp `
  --junitxml (Join-Path $report 'focused-three-fix.junit.xml') `
  -q
exit $LASTEXITCODE
```

After it passes, rerun the broader P5 command recorded in `02-final-regression-status.md`.

## Remaining blocker

Fresh focused and full JUnit evidence is still required. No staging, commit, or push was performed.
