# Groq wrong-answer linking and document Progress projection

## Observed 502 root cause

The live Groq response was valid JSON with a valid `flashcards` list, but the
previous review-only validator required every model card to include the exact
server UUID in `wrong_question_id`.  Qwen/Groq omitted that extra field, so the
validator rejected the response at `review_link / wrong_question_id` before
ReviewBatch publication.  This was a prompt/output-schema compatibility defect,
not an ACTIVE-publication, authentication, or provider-credential failure.

## Correction

Review generation is now deterministic and provider-independent:

- The server processes each persisted wrong question separately, with its own
  exact ACTIVE source/version/content-hash receipt.
- The prompt requests one grounded card for that single question, but does not
  ask the model to serialize a question ID.
- The server records the known persisted question ID in the atomic card artifact
  after schema and lexical concept-relevance validation pass.
- Any model `wrong_question_id` field is ignored. Missing, unknown, duplicate,
  and non-string forms cannot affect server attribution.
- A structurally valid but unrelated card is rejected; the batch becomes
  retryable FAILED with no partial Flashcard, artifact, mapping, or READY write.

This preserves owner/course checks, exact ACTIVE provenance, private answer
keys, atomic publication, and READY idempotency.  Three missed questions result
in three independently grounded, server-linked cards.

## Document-safe Progress

The Progress endpoint now provides a read-only `summary` and `documents`
projection for the Streamlit UI.  It shows only current authorized ACTIVE
document titles, completed submitted attempts, reviewed Flashcards, document
activity evidence, recommendations, and overall mastery only when every active
document has reliable evidence.

Historical topic/mastery data is associated with a current document only when
the stable stored topic exactly equals the current ACTIVE document ID.  Stale,
technical Moodle identifiers are preserved in storage but excluded from the
document projection.  There is no filename similarity matching, cross-course
lookup, record rewrite, recalculation, or recommendation-policy change.

Review Flashcards retain the stable document ID internally for mastery; their
visible deck label comes from the verified source filename (or `Ôn tập Quiz`).
The approved Flashcards layout and interactions were not changed.

## Verification (2026-11-01)

| Check | Result |
| --- | --- |
| Deterministic Groq-shaped missing/unknown/duplicate/non-string model-link cases | PASS; server attribution retained |
| Three RPC/REST wrong concepts | PASS; one relevant, grounded card per server question |
| Invalid but generic card rollback | PASS; no partial publish |
| Active-version/hash staleness, owner/course denial, answer privacy, READY idempotency, ratings | Covered by focused lifecycle/publication/integration tests |
| Progress document title, no-evidence document, stale-topic exclusion, summary counts, foreign-course denial | PASS |
| Required local regression matrix | 268 passed; `groq-linking-progress-regression.junit.xml` |
| Syntax checks and `git diff --check` | PASS |
| Scoped secret scan | PASS after review; matches were only `max_tokens` and the existing in-memory client-token attribute, with no credential values |

## Boundary

No Groq request, Moodle mutation, SQL Server write, `LMS_DeepTutor` access,
commit, push, merge, or deployment occurred.  A real provider confirmation
still needs separately authorized isolated SQL/Moodle resources and a bounded
Groq request budget.
