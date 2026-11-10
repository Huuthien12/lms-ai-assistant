# Authorization and publication invariants

Phase 2 keeps the existing order and authority boundary:

1. `/auth/me` verifies identity and returns authorized courses.
2. `verified_course` is restricted to that course list.
3. Course-switch cleanup continues to clear `work_*`, `quiz_answer_*`, and `card_review_*` keys before documents render.
4. The documents request returns backend-selected ACTIVE records. The UI merely displays them.
5. `can_sync` comes from the verified identity response; it alone governs whether existing resource/sync/retire controls are shown.

The following remain unchanged: `verified_session`, `verified_course`, `work_scope`, `work_messages`, `work_quiz`, `work_attempt`, `work_grade`, `work_review`, `work_review_ids`, `quiz_answer_*`, and `card_review_*` behavior. No publication/version validation, course/document authorization, request payload, or response parsing contract was changed.
