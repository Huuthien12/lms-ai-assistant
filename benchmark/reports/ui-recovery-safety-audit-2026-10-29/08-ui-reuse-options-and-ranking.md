# UI reuse options and ranking

Scores are 1 (poor/high risk) through 5 (strong/low risk), based on current source—not a runtime certificate.

| Criterion | A: restore old primary | B: retain verified frontend + old visuals | C: unified shell, incremental migration |
|---|---:|---:|---:|
| Visual/mockup fit | 5 | 4 | 5 |
| Authentication/isolation safety | 1 | 5 | 4 |
| Quiz/Flashcard safety | 1 | 5 | 4 |
| Session-conflict risk | 1 | 5 | 3 |
| Files/change surface | 2 | 4 | 2 |
| Rollback | 2 | 5 | 4 |
| Retest scope | 1 | 4 | 2 |
| Demo suitability after acceptance | 2 | 5 | 4 |

**Recommendation: B — PARTIAL REUSE RECOMMENDED — MIGRATION REQUIRED.** Keep `render_verified_learning` and all verified contracts as the sole behavioral path. Transplant theme, cards, layout, sidebar presentation, citations, empty/error presentation one bounded screen at a time. A reinstates known legacy auth/API/session assumptions. C can be a later evolution, but initially expands the migration surface and test burden.

No React/Next migration is justified by this audit; Streamlit is sufficient for the requested visual recovery.
