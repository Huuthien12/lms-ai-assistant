# DeepTutor Complete UI/UX Redesign — 2026-10-30

## 1. Scope and safety boundary

This change is presentation-only. It updates the authenticated Streamlit shell, login presentation, course cards, sidebar treatment, document presentation, tabs, spacing, and responsive CSS. It does not change `app.py:50–52`, routes, API request or response contracts, authorization, Moodle identity, ACTIVE publication checks, persistence, Ledger V2, or any Tutor/Quiz/Flashcard handler.

## 2. Files changed

| File | Change |
|---|---|
| `lms-dlu-demo/ui/components.py` | This task adds centralized learner-facing course names and updates the verified dashboard, document header/card, and legacy learner course components to suppress raw course codes. |
| `lms-dlu-demo/ui/theme.py` | Refined light indigo visual system, selected card state, login shell, responsive spacing, tabs, cards, and status presentation. |
| `lms-dlu-demo/verified_learning_ui.py` | Uses display names only in the sidebar/dashboard/document heading while retaining the original course key for selection, scope, URL construction, and authorization. |
| `tests/test_verified_learning_ui.py` | Adds mapping coverage and updates UI selector expectations while asserting the saved course key remains internal. |

The protected entrypoint is unchanged: `app.py:50–52` still imports `render_verified_learning`, calls it with `FASTAPI_URL`, and calls `st.stop()`.

## 3. Course display-name strategy

`ui.components.course_display_name()` is the single UI helper. It maps:

| Internal key | Learner-facing text |
|---|---|
| `INT1339` | Lập trình Python |
| `INT2001` | Lập trình Web nâng cao |

For another course, it uses a backend-supplied verified name when one is available. With no verified name, it uses the neutral text `Khóa học`; it never exposes the unknown raw key as a learner-facing name. The raw key remains the `selectbox` value, `verified_course` session value, `work_scope` member, and URL/API course parameter.

## 4. Learner-facing redesign

- Login is a bounded, responsive verification card; the existing token form and demo-login behavior are untouched.
- The sidebar now has a compact product identity, a clear authorized-course label, named course options, and the existing logout action.
- Dashboard cards show only course names and an explicit selected state. They do not introduce a second selection handler.
- Documents show the selected course name, actual ACTIVE count, actual sync capability, title, MIME metadata when supplied, and backend status. Version/hash/ID are not promoted into the learner card.
- Existing Streamlit loading spinners, empty `st.info`, and `show_error()` error mapping are retained. Tabs remain Documents, AI Tutor, Quiz, Flashcards, and Progress.
- CSS uses the existing light/indigo system, has focused selected/hover states, and reduces padding/tab density at the existing mobile breakpoint.

## 5. Data and authorization invariants

No backend code changed. The course key continues to drive:

- `/learning/courses/{course_key}` request construction;
- `verified_course` and `(owner_ref, course_key)` `work_scope`;
- existing cleanup of `work_*`, `quiz_answer_*`, and `card_review_*` keys on account/course scope changes;
- `can_sync`, resource lookup, ACTIVE-publication lookup, and existing sync/retire button handlers.

No fake course/document counts, document names, progress, ACTIVE states, or sync permissions were added. A dashboard card is visual only; the existing authorized sidebar selector remains the sole course-selection mechanism.

## 6. Protected functionality review

The following code paths were not edited: verified login, `/auth/me`, course authorization, API contracts, Quiz form/grading/review, Flashcard review, Tutor messages, persistence, and logout/session cleanup. `app.py` is unchanged. The diff contains no FastAPI router, database, Moodle, KB, publication, or Ledger change.

## 7. Validation results

| Check | Status | Evidence |
|---|---|---|
| Python syntax (`py_compile` for changed Python files) | PASS | Completed with exit code 0. |
| Scoped `git diff --check` | PASS | Completed with exit code 0. |
| Course-name helper test | PASS | `test_course_display_names_are_presentation_only` passed. |
| Authenticated Streamlit AppTest | BLOCKED | Initial run was blocked before AppTest by the known Windows sandbox `WinError 5` on Ledger V2 atomic rename in global `%TEMP%`. A rerun used an in-repo isolated temp directory, but the restricted command wrapper did not return a final pytest/JUnit result. |
| Five-case Phase 3C runner | NOT VERIFIED | No new runner summary/JUnit artifact was produced by the restricted wrapper. |
| Full UI suite | NOT VERIFIED | Do not infer the pre-redesign 16/16 result for this new diff. |
| Live desktop/mobile UI | NOT VERIFIED | No listeners were present on `127.0.0.1:8001` or `127.0.0.1:8502`; no service was started. |

The prior offline run `local-run-20261030-100136-5428beb8` remains historical baseline evidence only (5/5 Phase 3C and 16/16 UI tests); it is not claimed as validation of this redesign.

## 8. Screenshot evidence plan

Once the operator starts or points to an approved isolated runtime, capture authenticated screenshots at 1366×768 and 390×844 for login, dashboard/sidebar, selected course, documents with ACTIVE data, no-document state, API error state, and a non-sync-authorized course. Confirm that mapped names are visible and raw `INT1339`/`INT2001` are absent from learner-facing navigation/headings. Do not click sync, retire, or destructive actions during visual QA.

## 9. Live verification decision

**LIVE UI: NOT VERIFIED.** No runtime was started or altered by this task. The required live visual evidence must be captured only after explicit operator approval and against a proven isolated environment.

## 10. Acceptance and next steps

The presentation implementation is scoped correctly and preserves the protected entrypoint and internal identity keys. Offline acceptance is **not yet GO** because the changed authenticated AppTest and full suite require a fresh JUnit-confirmed run outside the restricted wrapper. From the repository root, run this in unrestricted Windows PowerShell, then inspect its generated JUnit summaries before approving live visual QA:

```powershell
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```
