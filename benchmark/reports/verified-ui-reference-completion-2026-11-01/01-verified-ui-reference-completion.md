# DeepTutor Verified — UI Reference Completion

**Date:** 2026-11-01  
**Branch:** `codex/verified-ui-reference-completion-20261101`  
**Scope:** verified read-only identity/course views and reference-mapped Streamlit polish. No production Moodle, SQL Server, Docker, provider, or legacy UI operation occurred.

## Result

The remaining supported reference gaps are now backed by two small verified read-only contracts:

- `GET /auth/me/profile` returns only the authenticated Moodle user ID, authorised-course count, and the fixed `VERIFIED` status. It does not return `owner_ref`, a bearer token, password, DPAPI data, or profile mutation capability.
- `GET /learning/courses/{course_id}/overview` reauthorizes the requested course, counts only current ACTIVE publications, and projects `can_manage_documents` only after the existing live `SYNC_COURSE_RESOURCE` capability check succeeds. It contains no student roster, learner history, grades, answer keys, or other learner activity.

The verified Streamlit surface adds `Tổng quan` and `Hồ sơ` tabs. Overview shows the factual ACTIVE-document count and, only if allowed, points a document manager to the already guarded Documents workflow. Profile is an explicitly disabled, read-only field and directs account/password changes to the authorised Moodle account-management flow. `lms-dlu-demo/app.py:50–52` remains unchanged, including `st.stop()`.

## Reference classification and outcome

| References | Existing verified source | Outcome |
| --- | --- | --- |
| `00`, `01`, `02`, `03`, `04`, `05`, `06`, `07`, `08`, `12`, `14`, `15`, `16`, `17` | current verified identity, ACTIVE publications, Tutor, Quiz, Flashcards, Progress, safe errors/empty states | retained from the 62-test UI Polish baseline; visual fidelity is improved where it is presentation-only |
| `09`, `10`, `11` lecturer/course overview | course scope, ACTIVE publications, live document-management capability | implemented safely as a real course overview; no roster, learner KPI, activity feed, enrolment, or course-management fiction was added |
| `13` settings/profile | current verified Moodle binding and enrolment scope | implemented as a self-only read-only profile; password/preferences/settings writes remain unsupported |

Pure visual differences remain visual work, not backend blockers: native Streamlit tabs replace route navigation; its spinner is retained for loading; no project-owned empty-state illustration exists. The prior reference inventory and 62-test evidence remain in `benchmark/reports/ui-polish-full-2026-11-01/01-ui-polish-full-implementation-and-verification.md`.

## Files and contracts

| File | Change |
| --- | --- |
| `lms-dlu-demo/verified_identity_router.py` | self-only, authenticated `/auth/me/profile` projection |
| `lms-dlu-demo/verified_learning_router.py` | reauthorized ACTIVE-publication overview with live capability projection |
| `lms-dlu-demo/verified_learning_ui.py` | real-data Overview and disabled read-only Profile tabs; no write endpoint added |
| `tests/test_verified_identity.py` | profile authentication, public-field exclusion, fail-closed coverage |
| `tests/test_verified_learning_integration.py` | overview course isolation, no-write assertion, private-data exclusion, capability transition coverage |
| `tests/test_verified_learning_ui.py` | rendered Overview/Profile integration assertions |
| `tests/ui_browser_fixture.py` | loopback-only synthetic endpoint support for browser verification; never imported by production |

## Security boundary checks

- Missing, invalid, and unavailable Moodle authentication for profile remains `401`/`503` and has no secret-bearing response.
- A foreign course request to Overview is `403`; the endpoint uses `access.scope(course_id)`, not client identity fields.
- The manager indicator is not a role guess: it is false unless capability evidence exists and the existing `SYNC_COURSE_RESOURCE` authorization succeeds.
- The overview test snapshots the isolated fake state before the request and proves it is unchanged afterward. No endpoint in this milestone accepts a request body or performs a write.
- `app.py:50–52` was checked directly and remains the verified `render_verified_learning(FASTAPI_URL); st.stop()` entrypoint.
- The scoped high-risk scan found no API key, password assignment, bearer credential value, DPAPI material, or private key. Its sole match is an existing negative assertion that `X-Internal-Api-Key` is absent from test client headers.
- No live service was contacted. The temporary browser API supplied synthetic fixture values only; tokens, cookies, browser storage, and credentials were not exported.

## Verification evidence

| Gate | Result | Evidence |
| --- | --- | --- |
| focused identity + integration + UI | **69 passed** | `benchmark/reports/ui-polish-full-2026-11-01/verified-ui-reference-extension-focused.junit.xml` |
| preserved UI baseline | **62 passed** | `benchmark/reports/ui-polish-full-2026-11-01/verified-ui-reference-extension-ui-baseline.junit.xml` |
| identity + integration + lecturer contract | **50 passed** | `benchmark/reports/ui-polish-full-2026-11-01/verified-ui-reference-extension-security.junit.xml` |
| syntax / whitespace | PASS | `py_compile` and `git diff --check` |
| browser UI | PASS | fresh named in-memory Playwright session with local fixture only |

Browser captures are sanitized synthetic-fixture evidence, not live Moodle proof:

- `C:\Users\sorik\.codex\visualizations\2026\10\30\01a18c86-c574-7b71-a6b2-dc944d49f94c\deeptutor-verified-overview-profile-reference.png`
- `C:\Users\sorik\.codex\visualizations\2026\10\30\01a18c86-c574-7b71-a6b2-dc944d49f94c\deeptutor-verified-profile-reference.png`

The named Playwright session and temporary loopback FastAPI/Streamlit processes were closed after capture; ports `8503` and `8504` were verified released.

## Accessibility and UI review

The pinned Web Interface Guidelines revision `434b7f91364665f2f733b310ec54809bf8f37937` was fetched for this review. The new UI relies on Streamlit's labelled disabled text input and semantic tabs, retains the framework skip link, uses visible focus styles already present in the shared theme, and has no icon-only control, gesture-only interaction, animation, or user-generated HTML addition. No actionable issue was found in the changed Overview/Profile surface.

## Unsupported work that requires separate approval

- password, profile, enrolment, user, course, or permission mutation;
- persisted user preferences;
- student roster, another learner's progress/attempts/reviews, staff activity/KPI dashboard, or analytics aggregates;
- course creation/management beyond the existing guarded document publication actions;
- activating legacy UI below `st.stop()`, production deployment, or live acceptance.

## Git and release status

The pre-existing UI Polish, Final Acceptance reports, P6–P8 work, and separate Quiz prompt experiment were preserved. This milestone is on an isolated feature branch and is **not staged, committed, merged, pushed, or deployed**. A final release allowlist/secret audit must cover the whole dirty worktree before any future publication decision.

**Milestone status: COMPLETE for the authorised read-only reference gaps.** Production deployment and Final Live Acceptance remain separately gated.
