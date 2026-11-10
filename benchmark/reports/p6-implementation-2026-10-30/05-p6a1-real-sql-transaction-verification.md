# P6-A1 real SQL Server transaction verification

## Decision

**BLOCKED — initial real SQL Server verification passed, but the full required concurrency and failure matrix is not yet covered.**

The repository has an opt-in real SQL acceptance fixture at `tests/manual/sql_final_team_acceptance.py`. It connects to `master`, creates a fresh `codex_acceptance_<uuid>` database, runs schemas/tests, and drops it in cleanup. This is architecturally suitable for disposable verification, but the current task explicitly prohibits automatically creating or deleting databases without explicit operator authorization.

The operator subsequently authorized the fixture's generated disposable database boundary. The application default database remains `LMS_DeepTutor` and was not used.

## Startup/schema findings

- `lms-dlu-demo/main.py` constructs LearningEvidenceRepository, QuizRepository, and VerifiedLearningRepository with the same `get_connection` factory.
- Their schema guards run at application/router startup and can create the new P6-A1 tables on whichever database the application connection targets.
- Therefore the test fixture is safe only because it supplies its own generated disposable database factory; importing/running the normal application against its default configuration could mutate `LMS_DeepTutor`.
- `VerifiedLearningRepository.ensure_schema()` adds `ReviewBatches` and `ReviewBatchCards` repeatably. The foreign keys can be created because the fixture initializes `QuizAttempts` and `Flashcards` first.

## Required approved test boundary

An operator must either:

1. explicitly authorize the fixture's isolated create/drop behavior on the local integrated-auth SQL instance; or
2. provision an empty disposable database named, for example, `DeepTutor_P6A1_Test_20261030`, and authorize schema creation only inside that database.

Before any run, the test command must independently assert:

- `DB_NAME()` equals the approved disposable name;
- server identity is the intended local test instance;
- the name is not `LMS_DeepTutor`, `master`, `model`, `msdb`, or `tempdb`;
- no credential-bearing connection string is logged.

The existing fixture requires a small guard change for option 2 because it currently owns create/drop of its generated database. That change should be made only after the operator selects the boundary.

## Real test results and evidence

`tests/manual/sql_final_team_acceptance.py::test_p6a1_real_sql_atomic_publication_and_lease` passed in both fixture modes: **2 passed**. JUnit: `p6a1-real-sql.junit.xml`.

The fixture created only generated `codex_acceptance_<uuid>` databases after confirming absence, used integrated authentication, and dropped each same-run generated database in cleanup. Synthetic quiz/attempt/card data only was used. The test verified a real SQL Server serializable transaction: stale lease publication rolls back without a card; the current lease atomically creates the Flashcard, owner/course artifact binding, batch-card mapping, and READY state; a later reservation returns READY unchanged.

Prior compatibility evidence remains `p6a1-compatibility.junit.xml` with 50 passed.

## P6-A1 status

**BLOCKED** pending the remaining real-SQL cases: injected failure at every publication stage, duplicate membership/unique-attempt assertions, expired reservation reclaim, and overlapping two-connection writer verification. Those tests must pass before P6-A1 can be accepted.
