# Safe incremental implementation plan (not executed)

| Phase | Files expected to change | Must preserve | Gate / rollback |
|---|---|---|---|
| 1 baseline/inventory | reports only | current Git/test evidence | snapshot hashes/status; revert only the new UI diff manually |
| 2 shell/theme/sidebar | `verified_learning_ui.py`, `ui/theme.py`, `ui/components.py` | verified entrypoint and keys | navigation/session test; remove only the bounded styling diff |
| 3 login | verified UI/components | `/auth/me`, token memory, DPAPI optional flow | invalid/expired token and logout; restore prior UI diff |
| 4 dashboard | verified UI/components | allowed course list/scope | no fabricated course data; empty/403 test |
| 5 courses/detail | verified UI/components | `verified_course`, `work_scope` cleanup | A->B course switch test |
| 6 documents/ACTIVE | verified UI/components | publication contracts/capability | no sync in unapproved test; ACTIVE/error states |
| 7 AI Tutor | verified UI/components | chat/history/citations/context | backend 403 + cited response live acceptance |
| 8 Quiz | verified UI/components | quiz/attempt/review contracts and `work_*` | rerun/double-submit/answer-key tests |
| 9 Flashcards | verified UI/components | card/review persistence | review ID/reload/progress tests |
| 10 settings/states | UI/components | no identity authority from UI | profile is display-only unless a verified API exists |
| 11 regression/live acceptance | tests + evidence reports only | DB/schema/provider boundaries | run only approved safe suites; stop on regression |
| 12 screenshots | reports/assets as approved | factual, real runtime evidence | capture only after live acceptance |

For every phase: small reviewable diff, no backend/API/schema change, no legacy handler restoration, no mocked production data, and no automatic Git rollback. Live services are mandatory for Moodle A/B/L identity, real course isolation, approved retrieval, provider generation, and true screenshots. All other source mapping, visual composition, and offline contract tests can proceed without them.
