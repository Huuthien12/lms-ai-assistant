# P6-A0 trusted per-question provenance

Date: 2026-10-30  
Baseline: `6a4d0107aa031b0e71a9c19153bf4c736397c6f6`

## Outcome

**GO for the next P6-A backend endpoint.** New quiz definitions now persist a server-derived `trusted_provenance` v1 object per question when, and only when, retained question source IDs match verified retrieval sources carrying canonical document/chapter, version, and content-hash identity. No P6-A endpoint or review batch was added.

## Canonical trust source

The canonical grouping is the verified retrieval source's `document_id`, retained as `chapter_id`. This repository has no verified topic taxonomy independent of documents, so it does not invent one. Source bindings are derived in `quiz_lifecycle._trusted_questions` from `VerifiedLearningContext.sources`, not provider topic claims, client fields, question prose, or answer data.

Each question retains every matching verified source binding. A future action must reject a multi-chapter binding as unavailable rather than select one silently.

## Persisted shape and compatibility

Example internal-only JSON stored inside `QuizDefinitions.questions_json`:

```json
{
  "question_id": "…",
  "source_metadata": [{"source_id": "…"}],
  "trusted_provenance": {
    "version": 1,
    "bindings": [{
      "source_id": "…",
      "chapter_id": "…",
      "version": "…",
      "content_hash": "…"
    }]
  }
}
```

The public quiz projection still excludes both source metadata and answer keys. Legacy definitions have no `trusted_provenance`; they remain readable and gradable unchanged, but the future P6 action must return `trusted_topic_mapping_unavailable`.

## ACTIVE source resolver

`verified_learning_router.trusted_question_context` is an internal async context manager for the future server-owned action. It:

1. accepts only v1 persisted bindings;
2. rejects missing, malformed, duplicate, or multi-chapter mappings;
3. reauthorizes the current scope;
4. obtains a fresh issued retrieval receipt for the canonical chapter;
5. verifies every persisted source/version/hash binding exists in that fresh verified context; and
6. yields the context only while its receipt is live.

It never treats stored context JSON or a source ID alone as authorization.

## Files changed

- `lms-dlu-demo/quiz_lifecycle.py`: v1 trusted provenance creation during server-side definition persistence.
- `lms-dlu-demo/verified_learning_router.py`: internal fresh-context resolver for future P6-A use.
- `tests/test_quiz_lifecycle.py`: verified-binding and legacy/P6-ineligible focused coverage.
- This report and JUnit evidence only.

## Migration

No SQL migration is required. The additive data is stored in the existing `questions_json` trusted definition payload. SQL Server schema and historical rows are unchanged; rollback is code rollback, leaving the extra JSON key harmless to older readers.

## Validation

| Command / evidence | Result |
| --- | --- |
| `tests/test_quiz_lifecycle.py` | 23 passed — `p6a0-quiz-lifecycle.junit.xml` |
| `tests/test_verified_learning_integration.py + tests/ai/test_quiz_service.py + tests/ai/test_quiz_semantic_grounding.py` | 132 passed — `p6a0-verified-learning-and-quiz.junit.xml` |
| Final affected sequential run: lifecycle + verified-learning integration | 50 passed — `p6a0-final-focused.junit.xml` |

The full 273-test P5 release suite was not repeated because no grading, public projection, provider, or SQL schema contract changed. The focused lifecycle, integration, generation, and semantic-grounding suites cover the changed definition path.

## Remaining P6-A work

Implement the authenticated attempt-only endpoint, durable batch reservation, transactional card/artifact persistence, and route-level authorization/idempotency tests. It must call `trusted_question_context`; it must not accept client topic/source/ownership/grading inputs.

