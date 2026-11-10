# Quiz grounding and UI fixes — 2026-10-30

## 1. Quiz root cause

The observed `answer_span_mismatch` occurs after the provider succeeds and after the selected evidence/source binding is accepted. The failing path is:

1. The authorized ACTIVE publication is retrieved and bounded into source blocks.
2. The server builds verbatim evidence units, then preselects one answer span per requested question.
3. `quiz_candidates[i]` binds a question index to one `evidence_id`, `answer_span_id`, and literal answer text.
4. Ollama returns structurally valid JSON, but its option named by `correct_option_id` is not presentation-equivalent to the literal bound span.
5. Semantic validation rejects the entire request before persistence with `answer_span_mismatch`.

This is a provider output-contract violation from `qwen2.5:3b`, not an ACTIVE-publication, retrieval, authorization, persistence, or grading defect. The validator correctly remains fail-closed.

## 2. Before/after Quiz validation evidence

Before and after the change, a non-literal answer is rejected with `answer_span_mismatch`; no invalid quiz is persisted. Case-only/Unicode/whitespace-only presentation differences retain the verified spelling, and a valid bound literal is accepted. The new prompt instruction labels `quiz_candidates[i].text` a **LOCKED LITERAL** and explicitly forbids generating, inferring, summarizing, or improving it.

No prompt, token, unpublished answer, or document content is recorded here.

## 3. Grounded generation change

`backend/services/ai/quiz_service.py` changes only the provider instruction. It does not alter candidate construction, semantic acceptance criteria, grading, public-result filtering, answer-key confidentiality, persistence eligibility, providers, or ACTIVE authorization. `tests/ai/test_quiz_service.py` now asserts the locked-literal instruction is sent.

## 4. Interactive course cards

Verified dashboard cards are now real Streamlit buttons with the Vietnamese course name as their accessible label, a full-width click target, pointer/focus behavior supplied by the native control, and selected primary styling. Both the sidebar selector callback and card callback pass through `select_verified_course()`, which writes only a key already present in the authorized course list. The existing downstream scope-change block remains the sole cleanup path for `work_*`, `quiz_answer_*`, and `card_review_*` state.

Internal keys stay internal: the widget session value, `work_scope`, and API URL continue to use the original course key.

## 5. Course-scope regression evidence

The callback cannot set an unauthorized key because it checks membership in the `/auth/me`-derived `allowed` list. On the next rerun, the pre-existing selector/scope code detects the changed `(owner_ref, course_key)` and clears course-specific state before document/chat/quiz/flashcard/progress requests are made. A fresh JUnit AppTest is still required to mark the requested two-course interaction scenario PASS.

## 6. Document layout change

The purple bar was caused by `.document-publication-card > div { flex:1 }`, whose higher specificity overrode `.document-publication-icon { flex:none }`. The selector now applies only to the text container: `> div:not(.document-publication-icon)`. The icon is fixed at 44px; the text area flexes; the ACTIVE badge remains right aligned. Rows are 64px minimum, neutral/white, compact, wrap long file names safely, and use the existing mobile wrap rule.

## 7. Desktop/mobile visual evidence

**NOT VERIFIED.** No listener was present on ports 8001, 8501, or 8502 during this task, and no runtime was started. Capture 1366×768 and 390×844 screenshots only against the operator-approved isolated runtime, click the two course cards, and inspect a long document filename before declaring visual PASS.

## 8. Regression evidence

| Check | Status |
|---|---|
| Python syntax for changed Python files | PASS |
| Scoped `git diff --check` | PASS |
| Focused semantic/AppTest pytest runs | INCOMPLETE — the restricted executor returned no final JUnit/exit evidence after starting pytest; no PASS is claimed. |
| Five Phase 3C cases and full UI suite | INCOMPLETE — historical 17/17 result predates this diff. |

Run the established runner from unrestricted Windows PowerShell and use its JUnit XML as the authority:

```powershell
& .\benchmark\scripts\run_phase3c_verification.ps1 -TimeoutSeconds 180 -IncludeFullUiSuite
```

Then run the relevant quiz semantic suite with a repository-local `--basetemp` to avoid the known sandbox-only Ledger V2 atomic-rename restriction.

## 9. Remaining provider limitation

The strengthened contract may improve compliance by small local models, but deterministic mocks cannot prove real Ollama behavior. If `qwen2.5:3b` still changes a locked literal, the correct result remains HTTP 422 and `answer_span_mismatch`; do not weaken validation. A model/configuration comparison needs explicit operator approval and a bounded isolated smoke test.

## 10. Decisions

| Area | Decision |
|---|---|
| Course-card interaction | NOT VERIFIED |
| Documents visual layout | NOT VERIFIED |
| Offline regression | INCOMPLETE |
| Real Ollama Quiz generation | NOT VERIFIED |

Overall decision: **NO-GO for final acceptance** until fresh JUnit evidence and operator-approved visual/live checks exist. The implementation preserves all protected security and grounding invariants.
