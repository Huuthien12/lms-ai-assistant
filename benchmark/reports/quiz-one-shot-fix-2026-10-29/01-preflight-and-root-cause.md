# Preflight and root cause

## Repository state

The worktree was already dirty before this task. `git status --short --ignore-submodules=all` reported modified application, test, and configuration files plus many untracked artifacts. No reset, clean, restore, or unrelated overwrite was performed.

The protected Streamlit entrypoint remains `lms-dlu-demo/app.py:50-52` (`render_verified_learning(FASTAPI_URL)` followed by `st.stop()`).

## Evidence reviewed

- Phase 2, 3, 3B, and 3C reports.
- Historical local run `ui-polish-phase-3c-2026-10-29/local-test-runs/local-run-20261029-234153-e32e6601`.
- Its authenticated-AppTest log, which records provider success followed by structural rejection at `options` and a retry with the same rejection.
- Its active-chapter Quiz log, which records HTTP 502 before the test assertion.

## Root cause

The shared `learning` fixture in `tests/test_verified_learning_integration.py` emitted an outdated evidence-first Quiz payload: two options and legacy `source_id`/`grounding_evidence`. `QuizService.generate_grounded_quiz` now requires four A-D options and binds each generated question to its supplied `quiz_candidates` through `evidence_id` and `answer_span_id`.

This explains both failures: the UI did not set `work_quiz` because generation correctly rejected malformed fake output, and the active-chapter Quiz endpoint surfaced the same rejection as HTTP 502. No production validator, authorization check, or Streamlit state transition was defective.

The historical runner summary also misclassified completed runs because it recorded a null exit code as FAIL. That was an independent runner defect.
