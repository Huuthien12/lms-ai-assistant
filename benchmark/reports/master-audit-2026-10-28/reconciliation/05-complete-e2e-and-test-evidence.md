# 05. Complete E2E and test evidence

## Evidence classes

This report separates current offline execution from historical runtime statements. No cloud call or live benchmark was made during reconciliation.

## Quiz E2E 27/10/2026

**Status: HISTORICAL USER-SUPPLIED LOG — RAW FILE UNAVAILABLE.** Repository-wide search did not find PID log or any of the six correlation IDs [FR-031](12-final-evidence-index.md#fr-031--quiz-e2e-2710).

| Course | Correlation ID | User-supplied outcome | E2E ms |
|---|---|---|---:|
| INT1339 | `931062863a9946c3b93099d89eaec0b5` | HTTP 200; structural/semantic/persistence/artifact PASS | 25,984 |
| INT1339 | `c81dcc1b0140472d906593697a41ed57` | same | 13,531 |
| INT1339 | `218b13a73ed441a094d4395fbe2895f9` | same | 13,016 |
| INT2001 | `4ada284c61d64145bd63747bc20941cf` | same | 12,344 |
| INT2001 | `60cec7cfd1584921bd5d83e820b0ae01` | same | 10,578 |
| INT2001 | `e4dff6c4a8604b8bbf32ff603fc86039` | same | 10,422 |

Also user-supplied: attempt/create, submit and review had HTTP 200 in some flows. This proves six claimed successful executions if the original log is accepted; it does not estimate a stable success rate or stem/distractor correctness.

## Flashcard and AI Tutor

| Feature | Implementation | Runtime evidence | Final status |
|---|---|---|---|
| AI Tutor | verified authorization/retrieval/prompt/guard/citation UI | no raw current E2E supplied in reconciliation | IMPLEMENTED, E2E NOT VERIFIED |
| Quiz generation | candidate-first + structural/semantic/all-or-nothing | six historical user-supplied successes | IMPLEMENTED, HISTORICAL PARTIAL E2E |
| Quiz attempt/submit/review | SQL lifecycle and ownership checks | user-supplied HTTP 200 events | HISTORICAL PARTIAL E2E |
| Flashcard INT2001 | grounded generation/persistence/review code | one user-supplied success | HISTORICAL SINGLE SUCCESS |
| Flashcard INT1339 | same | one failure after structural validation, before persistence | FAILURE OBSERVED; ROOT CAUSE UNKNOWN |
| Course authorization | live backend policy | focused tests/source | LIVE A/B/L MATRIX NOT VERIFIED |

Quiz success cannot be generalized to Flashcard or Tutor.

## Current offline tests

| Test class | Current result | Meaning |
|---|---|---|
| collection | 1,269 collected | inventory only, not PASS |
| Moodle trust | 19 PASS | personal identity/course/resource/download contracts |
| DocumentNormalizer | 9 PASS + 3 subtests | format/hash/normalization focused behavior |
| selected Quiz regression | 2 PASS, 32 deselected | selected candidate/batch behavior only |
| UI group | 29 PASS + 3 setup errors | sandbox temp atomic rename blocked full conclusion |
| auth/publication/AI/benchmark broad groups | bounded run incomplete | BLOCKED, not FAIL/PASS |
| historical dataset validator | PASS 30/30 | artifact integrity only, no provider call |

[FR-030](12-final-evidence-index.md#fr-030--current-test-evidence)

## Correct test namespace

- **LMS-01…10:** only teacher file/download/cache/course scenarios.
- **AUTH:** identity, enrollment, role, owner checks.
- **RAG:** retrieval/provenance/evidence behavior.
- **QUIZ:** candidate, schema, grounding, grading, persistence.
- **FLASH:** generation, persistence, review/mastery.
- **SEC:** CORS, secrets, SSRF, cross-course isolation.
- **BENCH:** dataset/run/evaluation integrity.

## Missing acceptance matrix

| ID | Scenario | Required evidence |
|---|---|---|
| AUTH-01 | Student A/B/Teacher L identity | sanitized `/auth/me` and allow-list |
| AUTH-02 | cross-course denial | 403 from backend, not UI hiding |
| SEC-01 | account switch | old history/session/context cleared |
| RAG-01 | correct file/version | resource→hash→KB→chunk→answer trace |
| RAG-02 | insufficient evidence | safe refusal/no fake citation |
| QUIZ-01 | 1/2/3 questions | generate, persist, attempt, submit, review |
| FLASH-01 | both courses | generate/review/mastery; preserve INT1339 failure evidence |
| LMS-07 | first/repeat sync | phase timing + dedup action; show bytes re-downloaded |

## Performance classification

- Six E2E values: HISTORICAL USER-SUPPLIED.
- Provider/retrieval stage values printed in Word/slide: historical user-supplied; raw unavailable.
- Moodle API/download/normalize/index first/repeat: NOT MEASURED.
- Official provider latency: HISTORICAL BENCHMARK, not demo E2E.

## Conclusion

The application has stronger evidence than “unit tests only,” because a six-request Quiz execution record was supplied. It has weaker evidence than “full E2E PASS,” because the raw log, current runtime replay, Tutor/Flashcard matrix and role isolation acceptance are absent.

