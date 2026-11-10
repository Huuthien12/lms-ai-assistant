# Existing UI component inventory

Status means execution status in the current Streamlit entrypoint, not a claim of runtime acceptance.

| Screen/component | Source | Status | Real backend | Reuse assessment / risk |
|---|---|---|---|---|
| Moodle login | `verified_learning_ui.py:161-204` | ACTIVE | `/auth/me` | Reuse behavior only; protects token validation. |
| Legacy login | `app.py:397-600` | INACTIVE | demo/local root probe | Style only; fixed demo identities are unsafe as primary auth. |
| Course picker | `verified_learning_ui.py:212-225` | ACTIVE | `/auth/me` | Reuse as authority-bound selector. |
| Dashboard / course cards | `app.py:663-811`, `ui/components.py` | INACTIVE | legacy `/courses`, `/moodle/courses` | Card/layout reuse possible; handlers not verified. |
| Course detail / document shell | `app.py:1116-1754` | INACTIVE | legacy materials/Moodle APIs | Component/style candidates only. |
| Documents / sync | `verified_learning_ui.py:229-257` | ACTIVE | verified `/learning/courses/{id}/...` | Reuse active behavior; sync is capability-gated. |
| AI Tutor | `verified_learning_ui.py:258-276` | ACTIVE | verified chat/history | Reuse behavior only via verified contract. |
| Quiz | `verified_learning_ui.py:277-337` | ACTIVE | verified quiz/attempt/review | Active and scoped; preserve IDs/state. |
| Flashcards / progress | `verified_learning_ui.py:353-404`, `:117-149` | ACTIVE | verified flashcard/review/progress | Active and scoped; preserve persistence flow. |
| Sidebar/theme/cards/citations | `ui/theme.py`, `ui/components.py` | MIXED | presentation helpers | Best reuse candidates after isolated review. |
| Settings/loading/empty/error | old helpers plus `show_error` | MIXED | partial | Styles may reuse; no claim all mockup states are implemented. |

Git history confirms the old shell was iteratively built in commits `1227fa75..e4881c3c`; no separate UI page file was found in current tracked source. No component was classified `GIT_HISTORY_ONLY`: old code remains in `app.py`. Several mockup concepts (full profile/settings and polished loading/error screens) have no one-to-one verified implementation and are `MOCKUP_ONLY` behaviorally.
