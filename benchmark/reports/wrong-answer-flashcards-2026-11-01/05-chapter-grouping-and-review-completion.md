# Flashcard chapter grouping and review completion

## Root cause

The Flashcard library grouped cards by their persisted `topic` or a display
fallback.  Normal generation, post-Quiz review, and historical records can use
different topic strings for the same document, including filenames and internal
identifiers.  Therefore one verified chapter fragmented into multiple decks.

## Correct grouping

The authenticated card projection now resolves membership from the card's
verified context sources against the current authorized ACTIVE document list.
Only a card with exactly one current ACTIVE document match receives a learner
deck label.  Labels are `Chương N`, derived from verified document metadata (or
a stable current-document order when no chapter number is supplied).  Raw
document/resource/topic identifiers remain server-side.

- `Tất cả` is the deduplicated union of currently eligible cards in verified
  chapter decks.
- Ordinary and post-Quiz cards for one exact document share the same chapter.
- An ACTIVE `Chương 2.pdf` review card is grouped under `Chương 2`.
- Ambiguous, withdrawn, or historical unmapped cards are preserved in storage
  and Progress, but are not falsely put into a learner chapter deck.

## Completion semantics

The existing persisted review state is now used for the active study queue:

- Revealing a card does not change its state.
- No rating: eligible.
- `AGAIN` / `Chưa nhớ`: remains eligible.
- `HARD`, `GOOD`, and `EASY`: leave the current queue under the existing
  unscheduled-review contract.
- Cards, ReviewBatches, LearningEvents, and review history are never deleted.
  On refresh/restart, the same persisted rating reconstructs the same queue.

The post-rating UI reruns so a completed card disappears from the current queue
immediately, while its historical learning evidence remains available to
Progress and mastery calculation.

## Verification (2026-11-01)

| Check | Result |
| --- | --- |
| Verified Chương 2 document plus Quiz-review card grouping | PASS |
| No duplicate deck labels, no raw technical labels, correct `Tất cả` counts | PASS |
| Unmapped history preservation without false chapter assignment | PASS |
| READY ReviewBatch question links and idempotency | PASS |
| `AGAIN` stays eligible; completed cards leave the current queue; ratings persist | PASS |
| Owner/course isolation, answer privacy, ACTIVE provenance/version/hash, Progress history | Existing focused coverage retained |
| Required local regression matrix | 269 passed; `chapter-grouping-regression.junit.xml` |
| Syntax checks and `git diff --check` | PASS |

## Boundary

No Moodle mutation, live Groq/Ollama call, real SQL Server write,
`LMS_DeepTutor` access, commit, push, merge, or deployment occurred.  Live
confirmation requires separately authorized isolated database and Moodle scope.
