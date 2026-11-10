# Regression and invariants

| Check | Result |
|---|---|
| `pytest tests/test_verified_learning_ui.py -k "not authenticated_streamlit and not quiz_and_flashcard_number and not invalid_login" -q` | **PASS** — 13 passed, 3 deselected, 1 unrelated deprecation warning |
| Frontend syntax compilation | **PASS** |
| Documents renderer smoke check | **PASS** |
| `git diff --check` on Phase 2 frontend files | **PASS** |
| AppTest-dependent cases | **BLOCKED** — wrapper limit |
| Active-chapter parameters | **BLOCKED** — wrapper limit |
| Approved live verification | **NOT RUN / BLOCKED — APPROVAL REQUIRED** |

Verified invariants remain intact by source/hash inspection: `app.py:50-52`; `/auth/me`; backend-authorized `verified_course`; course-switch cleanup for `work_*`, `quiz_answer_*`, `card_review_*`; backend-selected ACTIVE publications; backend `can_sync` gating; and non-mutating document-card rendering. No backend contract, Ledger V2 write behavior, production session semantics, or guarded action changed in Phase 3B.
