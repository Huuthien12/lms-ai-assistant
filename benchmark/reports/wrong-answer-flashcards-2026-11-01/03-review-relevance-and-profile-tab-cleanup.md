# Wrong-answer Flashcard relevance and Profile-tab cleanup

## Root cause and correction

The review endpoint grouped incorrect answers by chapter, then generated a fixed
five cards using only the first wrong question's context and the raw chapter ID
as its topic.  The model therefore had no authoritative instruction to cover
the other missed Quiz concepts and could fill the fixed count with generic
chapter cards.

The corrected path uses all persisted wrong questions in the chapter group:

- It creates one exact-ACTIVE receipt covering the union of their trusted
  source/version/hash bindings.
- It supplies only server-persisted question text and explanation to the
  grounded Flashcard prompt; option IDs and submitted answers are never passed.
- It requests exactly one card per wrong question, requires a unique
  `wrong_question_id` on every accepted model card, and rejects unlinked,
  duplicate, or incomplete outputs.
- It atomically stores each card's linked wrong-question ID alongside its
  verified context artifact.  ReviewBatch reservation, publication, retry, and
  READY idempotency are unchanged.
- It derives the deck topic from the verified ACTIVE chunk filename, falling
  back to `Ôn tập Quiz`; the raw Moodle resource/chapter identifier is no longer
  used as the visible deck name.

The deterministic RPC/REST regression covers three missed concepts, one linked
card per question, and rejection of an unlinked generic card.  It is
provider-independent and made no Groq request.

## Profile tab

The verified-learning UI now has exactly these tabs, in order:

1. Tổng quan
2. Tài liệu
3. AI Tutor
4. Quiz
5. Flashcards
6. Progress

The Profile rendering and `/auth/me/profile` UI request were removed.  The
read-only backend endpoint, verified Moodle identity, authorization, session
handling, and logout are retained.  A legacy `verified_learning_tab == "Hồ sơ"`
session state is normalized to `Tổng quan` before rendering.  No Flashcards
layout, theme, controls, or interaction behavior changed.

## Verification (2026-11-01)

| Command group | Result |
| --- | --- |
| Flashcard service, ReviewBatch integration, Streamlit UI | 141 passed; `relevance-and-profile-focused.junit.xml` |
| Quiz lifecycle, semantic grounding, Flashcard service, verified learning/integration/UI, verified publication | 262 passed; `relevance-profile-regression.junit.xml` |
| Python syntax compilation for changed implementation | PASS |
| `git diff --check` | PASS |

The unchanged backend identity/profile endpoint remains covered by its existing
identity tests; it was intentionally not removed.  Existing integration tests
also retain owner/course denial, stale ACTIVE source rejection, answer-key
privacy, provider-failure rollback, review ratings, and idempotent READY-batch
coverage.

## Live status

No Moodle mutation, SQL Server write, Groq call, `LMS_DeepTutor` access,
commit, push, merge, or deployment occurred.  A real provider confirmation
requires a separately authorized isolated database, synthetic source, and
bounded provider budget.
