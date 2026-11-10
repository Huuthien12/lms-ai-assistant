# 03. Role and security acceptance results

## Role profile result

| Testcase | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence path |
|---|---|---|---|---|---|---|
| AUTH-01 identity A/B/L | current Windows account can decrypt the provisioned DPAPI blobs | load each profile and call `/auth/me` | identity returned for Student A, Student B and Teacher L | blobs exist and ACL inheritance is disabled; all three decrypt attempts returned `DemoSecretUnavailable` without returning a value | **BLOCKED** | `lms-dlu-demo/demo_quick_login.py`; 01 summary |
| AUTH-01 enrollment allow-lists | AUTH-01 complete | list allowed courses per identity | Moodle list differs only according to actual enrollment | cannot execute without token | **BLOCKED** | `deeptutor_integration/moodle_trust.py` |
| AUTH-02 cross-course denial | authenticated student with a course outside their list | backend request/query for out-of-scope course | HTTP 403, not frontend-only hiding | offline policy and runtime-router mocks exercise denial paths; live HTTP 403 not collected | **BLOCKED** | `tests/deeptutor_integration/test_moodle_trust.py`; `tests/test_runtime_query_authorization.py` |
| SEC-01 account switch | FastAPI/Streamlit running and two real profiles | switch A→B and inspect cleared session/history/context | no A state survives for B | app services are not running; no state-changing browser test made | **BLOCKED** | `lms-dlu-demo/verified_learning_ui.py`; `lms-dlu-demo/verified_identity_router.py` |
| secret handling | protected blob storage | inspect code/probe behavior without emitting a token | fail closed; no secret in console | no token printed; missing/decryption failure yields `DemoSecretUnavailable`; quick login defaults off | **PASS** | `tests/test_demo_quick_login.py`; 01 summary |
| backend course isolation | mock identities and request payload | forge user/course/KB combinations | 401/403 before retrieval/provider | test suite includes forged principal and cross-course paths; 51 focused regression tests passed | **PASS (offline)** | `tests/deeptutor_integration/test_course_authorization_policy.py`; `tests/test_runtime_query_authorization.py` |

## Security conclusion

There is no observed credential disclosure or observed cross-course bypass in this pass. That is not the same as a live A/B/L security acceptance PASS. The sole blocker is practical: run the sanctioned profile test from the Windows user context that provisioned the DPAPI values, then retain only sanitized identity/course IDs and HTTP statuses.
