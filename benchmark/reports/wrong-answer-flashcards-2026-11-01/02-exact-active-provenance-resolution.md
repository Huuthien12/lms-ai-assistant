# Wrong-answer Flashcard provenance resolution

## Decision

The post-Quiz Flashcard path now resolves the exact source binding persisted with
each Quiz question from the current ACTIVE publication manifest.  It no longer
uses semantic retrieval to decide whether a persisted source is still the same
source.

## Root cause

The previous implementation passed the persisted Quiz question to the normal
semantic retrieval path and compared the returned chunk tuple
`(source_id, document_id, version, content_hash)` with the persisted binding.
Semantic ranking may legitimately choose a different verified chunk from the
same unchanged ACTIVE publication.  That made a correct ACTIVE source look
stale and produced the operator-observed unavailable-source result.

This is case B from the recovery investigation: a false mismatch caused by an
unconstrained semantic re-query.  A changed version, hash, withdrawn document,
or missing exact manifest member remains a genuine stale-provenance rejection.

## Minimal implementation

- `deeptutor_integration/full_source_adapter.py` exposes the already-supported
  full-source `manifest` operation.
- `VerifiedPublicationService.provenance_context()` validates every persisted
  source/version/hash binding against both the ACTIVE ledger record and the
  current provider manifest, then issues a normal short-lived verified receipt
  containing only those exact chunks.
- `trusted_question_context()` uses that receipt for wrong-answer Flashcards.
  It still reauthorizes the current course scope and maps stale provenance to
  the existing public-safe retry/unavailable response.

No client provenance, answer key, document text, Moodle credential, or model
response is trusted or logged by this change.  The normal semantic context path
for Tutor/Quiz remains unchanged.

## Regression evidence (2026-11-01)

| Evidence | Result |
| --- | --- |
| `tests/test_verified_publication.py`, `tests/test_verified_learning_integration.py`, `tests/test_verified_chat_integration.py` | 78 passed; `provenance-focused.junit.xml` |
| Quiz lifecycle, semantic grounding, Flashcard service, verified-learning, and verified-learning integration | 212 passed; `provenance-regression.junit.xml` |
| Verified-learning integration after the explicit three-wrong-answer scenario | 41 passed; `verified-learning-integration.junit.xml` |
| Python compilation of the changed implementation | PASS |
| `git diff --check` | PASS |

The focused coverage proves: three incorrect answers can publish one READY
ReviewBatch; repeat requests return the existing READY batch; semantic retrieval
is not called; the exact ACTIVE manifest is called; a real publication update
invalidates the old binding; deleted/stale bindings block generation; foreign
owner/course, answer-key privacy, pending/idempotent reservation, provider
failure rollback, ratings, and multi-chapter grouping remain covered by the
existing integration/lifecycle tests.

## Security and operational status

- ACTIVE lifecycle, source version/hash validation, course reauthorization,
  server-owned attempts, atomic ReviewBatch publication, and idempotency are
  preserved.
- The approved Flashcards UI was not modified.
- No Moodle, SQL Server, Groq, or `LMS_DeepTutor` write was performed.  No
  provider request was made.
- Targeted source/test diff review found no credential, DPAPI, or runtime
  artifact addition; `git diff --check` passed.

## Live verification

The real Groq startup-script reproduction was not rerun because that launcher
may target protected `LMS_DeepTutor`.  A fresh isolated database, synthetic
Moodle source, and bounded provider authorization are required for that live
acceptance step.  The deterministic resolver itself is fully exercised by the
provider-independent tests above.
