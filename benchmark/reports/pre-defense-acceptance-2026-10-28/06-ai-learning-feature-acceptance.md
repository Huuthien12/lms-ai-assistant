# 06. AI learning-feature acceptance

No new provider call was authorized or made in this pass. Therefore current Tutor/Quiz/Flashcard feature E2E is not upgraded from the reconciliation evidence.

| Testcase | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence path |
|---|---|---|---|---|---|---|
| RAG-01 source/version provenance | ACTIVE publication available | trace selected resource to version/manifest/context | only verified chunks from selected ACTIVE scope | resource 19 chain and manifest PASS; vector context return remains blocked | **BLOCKED (partial evidence)** | [05-resource-to-verified-context-trace.md](05-resource-to-verified-context-trace.md) |
| RAG-02 insufficient evidence | running local app, authorized user | ask unsupported question | safe refusal/no fake citation | code/tests exist but no live UI/result collected | **BLOCKED** | `backend/services/ai/grounded_chat.py`; reconciliation report 05 |
| QUIZ-01 | approved cloud call and isolated persistence | generate 1/2/3 questions, persist, attempt, submit, review | all-or-nothing verified Quiz and safe 422 on invalid batch | six historical user-supplied Quiz successes; raw log unavailable; no replay | **BLOCKED** | reconciliation FR-031; `tests/ai/test_quiz_semantic_grounding.py` |
| FLASH-01 INT2001 | same | generate/review/mastery in scoped course | verified feature lifecycle | one historical user-supplied success; no raw log/current replay | **BLOCKED** | reconciliation report 05 |
| FLASH-01 INT1339 | same | generate/review/mastery | same | historical structural-validation failure exists; root cause remains unknown | **BLOCKED** | reconciliation report 05 |

## Offline grounding evidence

`tests/ai/test_quiz_semantic_grounding.py` is mock-based and did not complete cleanly in this desktop shell; no PASS is claimed for it in this P1 pass. The broader safe suite that did complete contains publication, normalizer, quick-login and Moodle-trust coverage, reported in [07-offline-test-and-release-readiness.md](07-offline-test-and-release-readiness.md).

## Acceptance condition

For defense, capture one approved, bounded, sanitized execution each for Tutor, Quiz (two questions is sufficient for the functional demonstration) and Flashcard in an authorized course. Preserve status, latency, provider actually used, resource/version identifiers and persistence/review outcome; do not retain prompt, retrieved text, token, or API key. This is an AI-assisted feature demonstration, not a benchmark rerun.
