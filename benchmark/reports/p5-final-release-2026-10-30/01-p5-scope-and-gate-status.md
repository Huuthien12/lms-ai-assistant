# P5 scope and release-gate status — 2026-10-30

## Authoritative P5 scope

The authoritative specification is [`docs/srs/11-implementation-plan.md`](../../../docs/srs/11-implementation-plan.md), **Phiên 5 — Attempts + grading + explanation**:

1. persist quiz attempts and answers;
2. grade deterministically;
3. retrieve context for a wrong-answer explanation;
4. provide submit/review APIs;
5. reach milestone M2: a student takes a quiz and receives an explanation for a wrong answer.

This is the original P5 scope. It is not GitHub publication, deployment, or UI polish.

## P5 requirements and acceptance matrix

| Requirement | Evidence | Status |
|---|---|---|
| Attempt/answer persistence | `lms-dlu-demo/quiz_lifecycle.py` creates `QuizAttempts`/`QuizAnswers`; `tests/test_quiz_lifecycle.py::test_submit_persists_deterministic_grading_and_rejects_second_submit` | Implemented; fresh regression required |
| Deterministic grading | `backend/services/ai/grading_service.py`; repository submit uses `GradingService` | Implemented; fresh regression required |
| Submit API and owner/course checks | `lms-dlu-demo/verified_learning_router.py:323-332`; `tests/test_verified_learning_integration.py::test_foreign_attempt_owner_is_denied_before_grade_or_mutation` | Implemented; fresh regression required |
| Wrong-answer review | `lms-dlu-demo/verified_learning_router.py:334-379`; `backend/services/ai/explanation_service.py` | Implemented; fresh regression required |
| Explanation is not grading | `backend/services/ai/explanation_service.py:27,61`; `tests/ai/test_explanation_service.py` | Implemented; fresh regression required |
| Answer-key confidentiality | public projection in `quiz_lifecycle.py:301+`; integration/UI assertions | Implemented; fresh regression required |
| M2 vertical flow | `tests/test_verified_learning_integration.py::test_chat_quiz_grade_evidence_progress_and_explanation_vertical_flow` | Implemented; fresh regression required |

## Historical evidence only

`local-run-20261030-140741-e961342e` records 5/5 targeted cases and 17/17 UI tests with zero JUnit failures/errors/skips. It predates later UI, grounding, launcher, and demo-login changes; it is not a final release result.

## Gate decision

**P5 implementation: PASS (source and existing tests present).**

**Full post-P5 regression: INCOMPLETE.** The required fresh Windows runner and broader suites need an unrestricted Windows PowerShell execution that produces new JUnit artifacts. The Codex sandbox previously interrupted/failed to return final pytest evidence for AppTest runs. Per the master-task policy, no Git branch creation, staging, commit, or push has been performed.

Run from the repository root in unrestricted Windows PowerShell:

```powershell
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```

Then run the applicable broader deterministic suites with repository-local `--basetemp` and JUnit XML before resuming Gates 4–7.
