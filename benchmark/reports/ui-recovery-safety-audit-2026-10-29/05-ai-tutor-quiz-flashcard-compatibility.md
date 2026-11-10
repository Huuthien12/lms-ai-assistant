# AI Tutor, Quiz and Flashcard compatibility

## AI Tutor

UI `verified_learning_ui.py:258-276` calls `POST /learning/courses/{course}/chat`, renders returned citations, and uses scoped history. Router `verified_learning_router.py:259-273` resolves backend scope, calls verified chat, and persists only under that scope. Old chat behavior must not replace this handler.

## Quiz

UI generation is `:277-289`; attempt/submit/review follows `:290-337`. It keeps server-issued quiz and attempt IDs in `work_quiz`/`work_attempt`. Router `:275-379` authorizes, retrieves verified context, validates/generates, persists artifacts, owns quiz/attempt lookup, reauthorizes review, and returns a public projection. Repository `quiz_lifecycle.py:95-202` validates structure, serializes an active attempt, validates answers, writes grading/evidence transactionally, and prevents duplicate submit. UI must not expose answer keys, fabricate IDs, or retry post/submit without preserving idempotency semantics.

## Flashcards

The verified UI calls course-scoped generation/list and per-card review; router `verified_learning_router.py:381-430` authorizes, obtains verified context, persists artifacts, and returns scoped cards. Review IDs in `work_review_ids` must remain stable across reruns. A race in concurrent duplicate generation is documented in source as a future additive migration (`:210-217`), so parallel UI triggers should be prevented rather than papered over.

Compatibility verdict: retain verified handlers/API contracts; legacy Quiz/Flashcard pages are placeholders (`app.py:1076-1086`, `1749-1754`) and are **not** behavior-reuse candidates. Live Tutor and comprehensive Flashcard acceptance remain unverified; historical evidence is mixed (see reconciliation report 05).
