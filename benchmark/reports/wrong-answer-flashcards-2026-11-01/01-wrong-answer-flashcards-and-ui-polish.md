# Wrong-answer Flashcards and Flashcards UI polish

## Result

Offline implementation and regression verification are PASS.  No live startup,
provider call, Moodle mutation, protected-database write, commit, push, or
deployment was performed.

## Root cause and fix

The review endpoint already receives only the server-owned `attempt_id`; the
Streamlit chapter selector is not part of its request.  The failure originated
in `trusted_question_context` in `lms-dlu-demo/verified_learning_router.py`.
It requested a fresh ACTIVE context with the opaque persisted `chapter_id` as
the retrieval query.  In real semantic retrieval that identifier is not
evidence text and can fail to return the originally provenance-bound chunk,
causing `trusted_topic_mapping_unavailable` and the generic 409 UI message.

The endpoint now uses the persisted, server-authoritative Quiz question as the
fresh retrieval query while retaining the persisted chapter restriction.  It
still requires an unambiguous v1 provenance binding, current course
reauthorization, an ACTIVE source, exact source/version/chunk-hash match, and
the existing atomic ReviewBatch publication.  It accepts no client topic,
chapter, answer, course, or source identifier.

The UI maps the genuine stale/mismatched-provenance condition to an actionable
student-safe Vietnamese message.  It does not disclose answer keys or internal
source details.

## Flashcards UI

`docs/ui-reference/08-flashcard.png` was used as the visual target.  The
verified Streamlit screen now provides:

- a left topic-deck library derived from persisted card topics with real counts;
- a centre one-card study workspace with progress, reveal/hide, previous/next,
  citations, and the existing AGAIN/HARD/GOOD/EASY API rating contract;
- a right learning-mode and real review-statistics panel;
- sequential, deterministic random, and needs-review modes, with normal
  Streamlit-rerun state preservation;
- an honest empty state.  The application has no deck-creation API, so no fake
  deck-creation action is shown.

The existing blue/white theme is retained; the study card is larger, flatter,
rounded, text-safe, and uses responsive Streamlit columns (which stack on
narrow layouts).  Every count is calculated from authorized card data.

## Changed files

- `lms-dlu-demo/verified_learning_router.py`
- `lms-dlu-demo/verified_learning_ui.py`
- `lms-dlu-demo/ui/theme.py`
- `tests/test_verified_learning_integration.py`
- `tests/test_verified_learning_ui.py`

## Verification

| Command scope | Result |
| --- | --- |
| Verified-learning integration, Streamlit UI, Flashcard service, Quiz lifecycle | 161 passed, 0 failed, 0 errors, 0 skipped |
| Historical Quiz semantic/service/lifecycle compatibility command | 129 passed, 0 failed, 0 errors, 0 skipped |
| `py_compile` for changed Python modules | PASS |
| `git diff --check` | PASS |
| Changed-file secret-pattern scan | PASS |

JUnit: `focused.junit.xml` and `quiz-compatibility-130.junit.xml` are in this
report directory.  The latter filename preserves the requested historical
baseline name, but its fresh collected count is 129 rather than the prior 130;
this report intentionally does not claim an unexecuted 130th test.

The integration assertions cover wrong answers, ACTIVE provenance refresh,
READY/idempotent ReviewBatch behavior, no answer-key disclosure, foreign-owner
and revoked-course rejection, stale/deleted sources, provider failure,
multi-chapter grouping, rating persistence, and progress.  The UI suite covers
the action, reveal/rating flow, persisted state, real deck grouping, and all
three study modes.

## Groq and live verification

The fix is provider-agnostic: it changes only the verified retrieval query and
does not alter the provider abstraction, prompt, or Flashcard validator.
Groq compatibility is therefore covered by the existing abstraction tests, not
by a new paid/live request.

Live verification requires separate authorization for an exact fresh isolated
database and provider request budget.  The protected `LMS_DeepTutor` database,
Moodle content, users, and enrollments remain untouched.
