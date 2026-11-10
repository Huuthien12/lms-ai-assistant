# P6-A1 atomic review-batch persistence

## Status

**BLOCKED for completion:** implementation establishes the intended shared SQL Server transaction boundary, but no isolated real SQL Server environment was available in this task to verify database uniqueness, rollback, or concurrent writers. Mock-only evidence would not satisfy the stated completion gate.

## Transaction boundary

`VerifiedLearningRepository` shares `get_connection` with `LearningEvidenceRepository`, `QuizRepository`, and `VerifiedLearningArtifacts` in `lms-dlu-demo/main.py`. The new methods use one connection and one serializable transaction:

- `reserve_review_batch()`: short reservation transaction; no provider/retrieval work.
- `publish_review_batch()`: inserts Flashcards, owner/course artifact bindings, batch/card rows, then transitions the matching lease to READY atomically.

## Additive schema

`ensure_schema()` creates:

- `dbo.ReviewBatches`: PK batch ID; unique FK `attempt_id`; server owner/course; PENDING/READY/FAILED state; lease; provenance JSON; timestamps.
- `dbo.ReviewBatchCards`: PK batch/card; FKs to batch and Flashcard; canonical chapter ID.

This is repeatable, additive SQL embedded in the existing startup schema guard. It has not been applied to a live database. Rollback is forward recovery: mark failed/retry reservations; do not drop populated tables.

## Recovery and idempotency

A unique attempt association prevents two successful batches. READY is returned unchanged; a PENDING reservation is re-leased for bounded retry. Publication compares the lease under lock, so a stale worker cannot mark READY. AI work is explicitly outside transactions.

## Security

All methods receive the server-derived authorized scope and compare owner/course inside the database transaction. Cards retain their verified context; incomplete batches have no READY state and no planned public route.

## Files changed

- `lms-dlu-demo/verified_learning_repository.py`
- `benchmark/reports/p6-implementation-2026-10-30/p6a1-compatibility.junit.xml`
- This report.

## Tests

`tests/test_quiz_lifecycle.py tests/test_verified_learning_integration.py`: **50 passed**, sequential, JUnit at `p6a1-compatibility.junit.xml`.

These are compatibility tests only. No real SQL Server concurrency/rollback test ran, and no post-quiz API endpoint was added.

## Remaining work

Before P6-A endpoint work, run focused repository tests against the isolated SQL Server fixture in `tests/manual/sql_final_team_acceptance.py` or another disposable SQL Server database. Add failure-injection and multi-connection concurrency coverage for the new methods. Then implement the authenticated attempt-only endpoint.

