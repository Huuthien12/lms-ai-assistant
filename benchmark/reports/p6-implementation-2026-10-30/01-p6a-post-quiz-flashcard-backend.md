# P6-A post-quiz flashcard backend — blocked pre-implementation finding

Date: 2026-10-30  
Repository: `D:\DeepTuTor-verified`  
Baseline inspected: `6a4d0107aa031b0e71a9c19153bf4c736397c6f6`

## Decision

**BLOCKED — no backend code was changed.** The current persisted quiz model does not have the trusted, unambiguous per-question topic mapping required to implement the requested “wrong topics → grounded review batch” flow safely.

The task explicitly requires stopping rather than deriving topics from untrusted client data when that trusted mapping is unavailable. Inventing a mapping from prompt text, provider output, an answer, or client data would weaken the verified-learning boundary.

## Existing implementation reused / inspected

| Concern | Existing trusted implementation |
| --- | --- |
| Authentication and course scope | `lms-dlu-demo/verified_learning_router.py` uses the existing Moodle authorizer, `owned_attempt`, and `access.scope`. |
| Attempt owner, course, completion | `lms-dlu-demo/verified_learning_repository.py::attempt` reads `QuizAttempts`; `quiz_lifecycle.py::submit` checks owner/course and records `SUBMITTED`. |
| Deterministic correctness | `QuizAnswers` stores `attempt_id`, `question_id`, selected option, and server-calculated `correct`; `QuizRepository.submit` uses `GradingService`. |
| Quiz provenance | `QuizDefinitions.questions_json` preserves question IDs and stable source IDs; `context_json` preserves verified retrieval context. |
| Grounded flashcard validation/persistence | `learning_generation.py::LearningGenerationService`, `backend/services/ai/flashcard_service.py`, and `learning_evidence.py::register_flashcards`. |
| Current active-source validation | `LearningGenerationService._context` requires a currently issued, revalidated learning-context receipt. |

## Exact trusted-data gap

`lms-dlu-demo/quiz_lifecycle.py::_trusted_questions` retains a question ID and a list of stable `source_id` values. It deliberately does **not** persist a question topic, chapter, or source-to-topic mapping. `QuizDefinitions` stores only one `topic` for the whole quiz.

This is insufficient for a completed attempt containing incorrect questions from more than one concept. A per-quiz label cannot safely identify the topic(s) to review for each wrong question. The task expressly cautions not to assume every persisted question has a usable topic field; this repository confirms that condition.

The related source issue is also material: a persisted `source_id` establishes provenance but the current retrieval interface does not expose a trusted “resolve this source ID to currently ACTIVE canonical material” operation for post-submit generation. Reusing an old serialized context would bypass the existing issued-receipt check; silently re-querying the course cannot prove the new retrieval corresponds to each wrong question's source.

## Why no endpoint was added

An endpoint accepting only `attempt_id` would correctly establish identity, ownership, course membership, submitted state, and incorrect question IDs. It could not complete the next mandatory step—derive unambiguous trusted wrong topics and their current ACTIVE source material. Falling back to the one quiz-level topic would misrepresent mixed-topic quizzes; falling back to client/model values would violate BR-03, BR-05, BR-21–23, and the P6-A restriction against untrusted topic/source identifiers.

Consequently no durable batch, migration, or route was added. Adding one would create a misleading durable association rather than a correct one.

## Minimal prerequisite before P6-A

Add an **additive trusted provenance field at quiz creation time**, not at request time:

1. Persist each validated question's canonical topic/chapter key and the verified source locator(s) used to ground it, alongside the existing `question_id` and source metadata.
2. Define a server-side resolver that verifies those locators remain ACTIVE and authorized before it issues a fresh generation context.
3. Version the provenance shape so historical quizzes without the mapping return a safe `trusted_topic_mapping_unavailable` result rather than attempting generation.
4. Only then add the attempt-only endpoint, batch reservation/unique `attempt_id`, atomic card/artifact persistence, and focused authorization/idempotency tests.

This is a small additive data-contract change, but it affects the P5 quiz generation and persisted-definition contract. It requires operator approval because the stated task prohibits altering that contract indirectly and requires preserving historical behavior.

## Security boundaries preserved

- No client-supplied owner, course, wrong-topic list, answer key, grading result, mastery, or source identifier was accepted.
- No stale/inactive source was reused.
- No quiz answer key or private learning content was exposed.
- No migration or live database action was executed.
- Existing review owner/idempotency rules remain untouched.

## Files changed

Only this report was created. Production source, tests, database schema, runtime data, Moodle, Docker, Git state, launcher, providers, and UI were not changed.

## Tests executed

None. The task requires not reporting tests as passing unless run. The accepted baseline evidence remains P5 273/0/0/0 and Phase 3C UI 17/0/0/0; it does not validate this missing trusted mapping.

## Remaining P6-B UI work

Blocked behind the same prerequisite. UI must not present a post-quiz generation action until the server can return a trusted batch or a safe unavailable state.

## Next decision required

Approve a narrowly scoped P6-A prerequisite to persist trusted per-question topic/chapter/source provenance during quiz creation, with explicit safe behavior for historical quizzes. After that, P6-A can implement the attempt-only endpoint and durable, idempotent batch without weakening P4/P5 safeguards.

