# Final live acceptance — end-to-end execution

## Actual execution outcome

An isolated writable SQL environment and local application startup were authorized and executed. The required Moodle administration identity was not available: both configured secure credentials returned `accessexception` for the read-only site-info capability check. Therefore the Moodle Login → Course → ACTIVE Document → Tutor → Quiz → Grading → Explanation → Flashcards → Progress → Mastery → Recommendations → Logout journey is **not executed**, rather than inferred from configuration or mocks.

| Journey stage | Automated evidence executed now | Live/manual result | Status |
| --- | --- | --- | --- |
| Identity, course ownership, logout | `test_verified_identity`, `test_learning_route_security`, `test_verified_learning_ui` | No approved Moodle identity | PENDING APPROVAL |
| ACTIVE publication, retrieval, stale/foreign source rejection | `test_verified_publication`, `test_verified_chat_integration`, `test_moodle_trust` | No real document mutation/read authorization | PENDING APPROVAL |
| Grounded Tutor | `test_grounded_chat`, `test_grounded_chat_router` | No approved provider/content request | PENDING APPROVAL |
| Quiz, deterministic grade, explanation | `test_verified_learning`, `test_quiz_lifecycle`, Quiz service/semantic tests, `test_explanation_service` | Isolated schema startup/restart passed; no Moodle-scoped Quiz may be created | PARTIAL |
| Wrong-answer review batches and four ratings | `test_verified_learning_integration`, `test_verified_learning`, `test_verified_learning_ui` | Isolated schema startup/restart passed; no Moodle-scoped batch may be created | PARTIAL |
| Progress, mastery, recommendations | Verified-learning integration/UI and `test_recommendation_service` | Isolated schema startup/restart passed; no approved learner evidence | PARTIAL |
| Restart persistence | Repository/fake coverage plus real schema restart | FastAPI/Streamlit restart passed; all business tables remain zero-row | PARTIAL |

The fresh vertical-flow test covers the safe equivalent sequence with isolated fixtures, including answer privacy, grading, evidence, explanation, post-Quiz card path, and mastery. It is automated integration evidence only. Historical P6 real-SQL evidence is recorded in `benchmark/reports/p6-implementation-2026-10-30/06-p6-final-acceptance.md` and is not claimed as fresh final-live execution.

## Execution-ready approved-environment procedure

1. Operator supplies an explicitly isolated test SQL database, approved Moodle test identities/course/document IDs, and provider/content budget; confirms no production target is in scope.
2. Record database backup/snapshot and initial schema before startup. Start FastAPI/Streamlit with only that isolated target; capture health endpoints.
3. Authenticate one student via `/auth/me`, select an authorized course and ACTIVE approved document, and ask one grounded question.
4. Generate a Quiz, intentionally submit a wrong answer, inspect private public DTO behavior, grade, and explanation. Capture only sanitized identifiers/screens.
5. Generate a post-Quiz review batch, verify idempotent repeat, rate AGAIN/HARD/GOOD/EASY, reload/re-authenticate, and confirm progress/mastery/recommendation stability.
6. Verify foreign-course denial with a separately approved test identity or preconfigured safe fixture; do not alter real enrollment merely for a negative case.
7. Log out, verify no stale private state, stop only the started processes, and clean/restore only the approved isolated database.

## Actual isolated-startup evidence

- Database: `codex_final_acceptance_20261031_a249d036f0ed`, verified absent before creation and never confused with `LMS_DeepTutor`.
- First clean startup: **FAIL**, safely isolated; SQL FK creation exposed router startup order dependency.
- Remediation: `f9411ef6` plus `tests/test_main_startup_schema_order.py`.
- Focused regression: **104 passed** (0 failures/errors) for startup order, Quiz lifecycle, verified learning, and integration.
- Corrected FastAPI startup, Streamlit startup, health checks, stop/restart, and post-restart zero-row schema check: **PASS**.
- Moodle-dependent workflow, persistence of actual learner evidence, and browser interaction remain blocked by missing authorized administration/user access.
- Acceptance cleanup passed: the named isolated database and its uniquely named local upload/log paths were removed after process shutdown and ownership verification.

## Resumed live execution — superseding outcome

Student A and Lecturer L passed real Moodle authentication and `/auth/me`; Student A has no sync capability and Lecturer L has it. Student A received one successful cited grounded Tutor response from local `qwen2.5:3b` with no fallback. The first 3-question Quiz timed out in the bounded provider stage; a one-question retry reached structural validation but was rejected by evidence-first semantic validation (`answer_span_mismatch`). Both failures left zero QuizDefinitions, QuizAttempts, QuizAnswers, Flashcards, ReviewBatches, ReviewBatchCards, and LearningEvents. Consequently grading, explanation, post-Quiz Flashcards, ratings, and nonzero mastery were not executed. Authorized zero-evidence progress/recommendation endpoints and Student A's public-safe `403 course_access_denied` on lecturer-only sync passed. Reauthentication and the ACTIVE source persisted after restart. Browser acceptance is pending because a separate Chrome automation session was unavailable and existing operator tabs were untouched.

Final cleanup passed: acceptance ports were released, the exact isolated database was absent after drop, and the acceptance runtime/upload paths were absent. No Moodle resource, enrollment, account, or protected database was altered during cleanup.

## Isolated browser execution — final delta

A separate acceptance Chrome profile successfully logged in as Student A, rendered `INT1339`, and showed the one ACTIVE synthetic document. The browser Tutor rendered a cited response naming `final-demo-md.md`. A one-question Quiz was attempted in the UI twice: once before and once after the narrow option-A prompt experiment. Both returned the public-safe `0/1 verified` message and saved no Quiz. Flashcards correctly remained empty and Progress rendered its no-learning-data state. Logout returned the isolated browser to the login screen. Thus browser login, document, Tutor, fail-closed Quiz UX, empty states, and logout are **PASS**; grade, explanation, wrong-answer Flashcards, ratings, mastery, and recommendations remain **NOT EXECUTED** because no valid Quiz was persisted.
