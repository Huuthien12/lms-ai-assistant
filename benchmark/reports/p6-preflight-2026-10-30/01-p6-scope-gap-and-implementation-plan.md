# P6 preflight — scope, gaps, and implementation plan

Date: 2026-10-30  
Repository examined: `D:\DeepTuTor-verified` only  
Baseline: `6a4d0107aa031b0e71a9c19153bf4c736397c6f6` (`project-main` merge)

## Method and evidence boundary

This was a source-and-test evidence audit only. No production or test code, Git state,
Moodle/SQL Server/Docker data, credentials, or runtime configuration was changed. The
working tree has no tracked modifications; pre-existing untracked artifacts were left
untouched.

Accepted evidence reused here:

| Evidence | Result |
| --- | --- |
| `benchmark/reports/p5-final-release-2026-10-30/regression/p5-full-legacy-quiz-fixtures-20261030.junit.xml` | 273 passed; 0 failures, errors, or skips |
| `benchmark/reports/ui-polish-phase-3c-2026-10-29/local-test-runs/local-run-20261030-152201-e0228af1/logs/full-verified-learning-ui.junit.xml` | 17 passed; 0 failures, errors, or skips |
| Prior quick-login/identity evidence | 8 passed, as supplied in the baseline |

Historical reports that predate the accepted P5 result are not used to downgrade that result.

## Authoritative roadmap

`docs/srs/11-implementation-plan.md` defines the next milestone as follows:

| Milestone | Explicit scope | Status of wording |
| --- | --- | --- |
| **P6 — Flashcards** | Retrieval → generator → database → review feedback; link quiz wrong topics → a flashcard set. This is the M3 review loop. | Explicit roadmap scope |
| **P7 — Progress / personalization** | Learning events, topic mastery, deterministic rule-based recommendations; adaptive difficulty is optional. The plan makes this conditional on stable P0/P1 work. This is M4. | Explicit roadmap scope |
| **P8 — Hardening and demo** | Test suite, security, fallback simulation, cross-course testing, screenshots/logs, README, sequence diagrams, and demo material. | Explicit roadmap scope; no additional numbered delivery milestone is defined |

The requirement mapping in `docs/SRS.md` is FR-22 (Flashcards, `docs/srs/04-flashcard.md`), FR-23 (Progress, `docs/srs/05-learning-progress-mastery.md`), and FR-24 (Personalization, `docs/srs/06-personalization-recommendation.md`).

### P6 requirements versus implementation recommendations

The P6 requirements are the grounded, course-scoped generation/persistence/review loop, and the post-quiz wrong-topic flow. `04-flashcard.md` requires short active-recall cards, no unsupported facts, duplicate avoidance, valid source attribution, 5–30 cards per set (configurable), stored `AGAIN/HARD/GOOD/EASY` feedback, and fail-safe handling of malformed model output. Its acceptance cases are FC-01 through FC-06.

`docs/srs/08-api-contracts.md` suggests REST endpoint shapes and the names `FlashcardSet`/`Flashcard`. Those are implementation recommendations, not a separate requirement to duplicate an already secure internal API. A P6 change should preserve the existing route style where possible.

## Current implementation coverage

### P6-specific gap assessment

| P6 requirement | Classification | Evidence |
| --- | --- | --- |
| Course/topic-scoped retrieval before generation | Implemented and verified | `lms-dlu-demo/learning_generation.py`; `lms-dlu-demo/verified_learning_router.py`; `tests/test_verified_learning_integration.py::test_generation_can_select_only_an_active_chapter[flashcards]` |
| Grounded card generation, schema validation, retry/fail-safe behavior | Implemented and verified | `backend/services/ai/flashcard_service.py`; `tests/ai/test_flashcard_service.py`; `tests/test_verified_learning.py` flashcard-schema tests |
| Persist generated cards and prevent exact duplicate persistence | Implemented and verified | `lms-dlu-demo/learning_evidence.py`; `tests/test_verified_learning_integration.py::test_flashcard_content_persists_and_review_evidence_is_idempotent`; `::test_exact_saved_flashcard_duplicate_is_not_persisted_again` |
| Transactional review feedback with allowed ratings | Implemented and verified | `lms-dlu-demo/learning_evidence.py`; `tests/test_quiz_lifecycle.py::test_flashcard_registry_review_idempotency_and_server_scope` |
| Owner/course isolation for generation and review | Implemented and verified | `lms-dlu-demo/verified_learning_router.py`; `tests/test_verified_learning_integration.py::test_course_b_cannot_generate_course_a_material[flashcard]`; `tests/test_quiz_lifecycle.py::test_review_request_forbids_client_mastery_and_scope_fields` |
| UI generation, review, and progress presentation | Implemented and verified | `lms-dlu-demo/verified_learning_ui.py`; `tests/test_verified_learning_ui.py::test_authenticated_streamlit_chat_quiz_grade_progress_and_logout`; Phase 3C 17/17 evidence |
| Quiz result → server-derived wrong topics → review set | **Partially implemented** | Quiz grading and normal topic-based generation exist, but no `attempt_id`/wrong-topic generation flow or named post-quiz set was found in `verified_learning_router.py`, `learning_generation.py`, or tests. |
| Explicit set/provenance semantics for a post-quiz batch | **Unclear / requires an implementation decision** | Individual cards are registered and persisted. The SRS requires a set named/associated with the quiz; current sources do not show a distinct persisted `FlashcardSet` abstraction. |

### Related system audit

| Area | Assessment and evidence |
| --- | --- |
| Moodle verified authentication and course authorization | Implemented and regression-covered: `lms-dlu-demo/verified_identity_router.py`, `course_query_auth.py`, authorization used by `verified_learning_router.py`; identity/authorization coverage in `tests/test_verified_identity.py` and runtime-query authorization tests. |
| Verified document retrieval and ACTIVE publication | Implemented and covered: `deeptutor_integration/verified_publication.py`, verified context/publication adapters, `tests/test_verified_publication.py`; generation tests restrict selection to active chapters. |
| AI Tutor / grounded chat | Implemented and covered: demo verified chat and `backend/services/ai/grounded_chat.py` paths, exercised by verified-learning and UI integration tests. |
| Evidence-first Quiz, persistent attempts, deterministic grading, grounded explanations | Implemented and accepted in P5: `backend/services/ai/quiz_service.py`, grading/explanation services, `lms-dlu-demo/quiz_*` workflow/router paths; the accepted P5 JUnit result is 273/0/0/0. |
| Learning progress and Ledger V2 | Already implemented ahead of the P6/P7 boundary: `lms-dlu-demo/learning_evidence.py`, `backend/services/ai/mastery_service.py`, and `deeptutor_integration` Ledger V2 lifecycle. Review evidence is server-derived and feeds recomputation. |
| Recommendations | Implemented ahead of P7 as deterministic support: `backend/services/ai/recommendation_service.py`; retain its non-grade/advisory role. |
| Groq/Ollama and fallback providers | Existing provider abstraction and tests: `backend/services/ai/learning_provider.py`, `ollama_provider.py`, `demo_chat_provider.py`; `tests/ai/test_learning_provider.py` and `tests/ai/test_demo_chat_provider.py`. |
| Streamlit UI | Existing verified learning UI supports quiz, flashcards, feedback, and progress; Phase 3C evidence is 17/17. |
| Windows launcher / demo quick login | Existing local-demo launcher and opt-in identity behavior are covered by `tests/test_demo_quick_login.py`. P6 must not move tokens or authentication decisions into the UI or launcher. |

## Security invariants for P6

The implementation must preserve the relevant SRS business rules:

1. Enforce verified identity, owner scope, and course authorization at the server boundary; never trust a client-supplied user, course, mastery, or wrong-topic list.
2. Obtain only canonical ACTIVE material in the authorized course (BR-03 and BR-05).
3. Derive an attempt's wrong topics from the persisted, authorized attempt and grading result; reject an attempt from another user or course.
4. Reuse grounded retrieval and flashcard schema validation. Malformed provider output must never be persisted (FC-06).
5. Preserve review ownership and idempotency (BR-22/BR-23); a review cannot change another student's mastery.
6. Do not reveal answer keys, prompt overrides, Moodle tokens, passwords, or private learning content in error messages, logs, UI state, or the launcher.
7. Keep course isolation and atomic persistence/rollback behavior exercised by the existing integration tests.

## Minimum live verification before release

Reuse the accepted P5 and Phase 3C suites; do not rerun broad parallel suites for this preflight. After P6 implementation, the smallest meaningful live verification is:

1. Login as a student and lecturer; confirm `/auth/me` identity and role presentation.
2. Confirm one course cannot list, retrieve, generate from, or review another course's material.
3. Confirm only an authorized ACTIVE document may feed Tutor, Quiz, and Flashcards.
4. Run Tutor and evidence-first Quiz generation, then submit → grade → grounded explanation.
5. From that submitted attempt, generate review cards from server-derived wrong topics; confirm cards are grounded, saved as one identifiable review batch, and do not copy quiz questions directly.
6. Submit all four review ratings and confirm owner-scoped progress/mastery updates and idempotency.
7. Exercise configured provider selection and one provider failure without exposing secrets or producing a partial READY artifact.

This intentionally excludes credential disclosure and private document inspection.

## Sequential P6 work packages

| Order / package | SRS reference and smallest change | Main files / dependencies | Tests and acceptance | Risk |
| --- | --- | --- | --- | --- |
| 1. Freeze the server contract | FC-05; BR-05, BR-21–23. Specify a server-owned “generate review cards from completed attempt” action. The request carries only an attempt identifier; scope and wrong topics are derived server-side. | `verified_learning_router.py`, existing quiz/attempt repository and `learning_generation.py` | Unit tests for missing, foreign-user, cross-course, ungraded, and no-wrong-topic attempts. | Medium |
| 2. Reuse generation pipeline | FC-01, FC-03, FC-06. Resolve canonical course/topic context from the persisted attempt, then delegate to existing `LearningGenerationService` and `FlashcardService`. | Existing authorization/context/generation services; no new provider abstraction | Assert source grounding, malformed-output fail-safe, allowed ACTIVE material, and no quiz-question copy. | High — trust boundary |
| 3. Persist batch provenance atomically | FC-05 and BR-34/BR-36. Add only the minimal persisted association needed to identify one post-quiz review set and make a repeated request idempotent. | `learning_evidence.py` and its existing SQL transaction pattern | Repository/integration tests for same-attempt idempotency, rollback, owner/course scope, and audit-friendly provenance. | High — persistence/migration |
| 4. Expose the existing UI flow | FC-01, FC-04, FC-05. Offer the action after a completed graded quiz and render the returned batch using existing flashcard/review components. | `verified_learning_ui.py`, route client calls | UI test for successful path and no-wrong-topic state; retain existing 17 UI regression coverage. | Medium |
| 5. Release regression pass | P6 acceptance FC-01…FC-06; BR-03/05/21–23 | Existing targeted tests plus P5 regression list | Run focused P6 tests, then required single-worker regression and the minimum live checks above. | Medium |

### Recommended first coding task

Implement the server-owned action that generates review flashcards from a completed, authorized attempt. It should derive wrong topics and canonical context internally, then call the existing guarded generation/persistence path. This closes the only explicit P6 functional gap without redesigning providers, authentication, grading, or the UI.

Do not start with scheduling/spaced repetition, adaptive difficulty, study plans, or a general-purpose new API layer: they are P2/P7 work or implementation flexibility not required to close P6.

## Readiness decision

**GO — scoped P6 implementation.** The repository has stable P4/P5 foundations and the large majority of P6 is already implemented and regression-covered. The remaining P6 work is narrow but security-sensitive: server-derived wrong-topic flashcards with durable, idempotent post-quiz provenance. Final release remains contingent on the targeted P6 tests, the accepted regression suite, and the live authorization/provider checks listed above.
