# Authorization regression

## Static invariants retained

- `/auth/me` remains the identity/course authority before document rendering (`verified_learning_ui.py:207-221`).
- `verified_course` remains constrained to backend-returned `course_key` values; an invalid stored selection is removed before rendering (`:219-221`).
- Course scope change still clears `work_*`, `quiz_answer_*`, and `card_review_*` state before the documents tab (`:222-226`).
- ACTIVE records remain backend-selected by `GET /learning/courses/{course}/documents`; the UI only constructs a display map (`:234-237`).
- `can_sync` is still read from the backend course record and gates resource/sync/retire controls (`:237-257`).
- Card rendering has no button, callback, request, or mutation path. Existing buttons/keys remain the only mutation trigger.

## Evidence level

No unauthorized capability, fabricated ACTIVE status, or client-side authority rule was introduced by Phase 2/3. This is static/source and offline-renderer evidence. Live `/auth/me`, course-switch isolation, and server-side 403 behavior are **BLOCKED — APPROVAL REQUIRED** because no approved runtime is available.
