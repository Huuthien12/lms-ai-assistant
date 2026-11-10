# 02. LMS-01 to LMS-10 results

Status is deliberately strict: a source implementation or offline mock does not turn a required live scenario into PASS.

| ID | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence path |
|---|---|---|---|---|---|---|
| LMS-01 | Moodle healthy; personal profile usable | call site-info with a real token | sanitized 200 or safe token error | Moodle health PASS; 19 mocked trust tests pass; real profile token unavailable to this process | **BLOCKED** | `tests/deeptutor_integration/test_moodle_trust.py`; 01 summary |
| LMS-02 | A/B/L tokens usable | obtain each enrollment list | exact Moodle enrollment allow-list | three protected-token loads fail closed here | **BLOCKED** | `lms-dlu-demo/demo_quick_login.py`; 01 summary |
| LMS-03 | Student A authenticated | list INT1339 resources and exclude INT2001 | course-scoped resource list | live list not callable without A token | **BLOCKED** | `deeptutor_integration/moodle_trust.py`; `tests/test_runtime_query_authorization.py` |
| LMS-04 | authorized resource + token | download one PDF, record byte count/source SHA | intact PDF and source hash | historical ledger carries source hash; no current authorized download was made | **BLOCKED** | `.deeptutor-runtime/moodle-ingestion-ledger-v2.json`; report 05 |
| LMS-05 | account with empty/no-document course | request course resources/UI state | explicit empty state; no partial tombstone | site-course metadata has zero resources, but no live UI/API result | **BLOCKED** | reconciliation evidence FR-011; `moodle_trust.py` |
| LMS-06 | account lacks target course/resource | request target at backend | safe backend 403 | mocked authorization paths pass; no live token/profile test | **BLOCKED** | `tests/deeptutor_integration/test_moodle_trust.py`; `tests/test_runtime_query_authorization.py` |
| LMS-07 | disposable source or approved non-ACTIVE test plan | first then repeat single-document sync | byte-download timing plus deduplicated artifact/index action | source confirms there is no byte cache; no timing or sync executed | **REQUIRES APPROVAL** | `deeptutor_integration/moodle_publication.py`; reconciliation FR-014 |
| LMS-08 | disposable resource + backup/rollback | update source and sync | new ACTIVE; old superseded; old ACTIVE retained on failure | lifecycle behavior has unit coverage only; no live update made | **REQUIRES APPROVAL** | `tests/test_verified_publication.py`; `verified_publication.py` |
| LMS-09 | existing ACTIVE resource and local engine | trace resource → hashes/version → publication → manifest/context | one complete verified chain | staging/ledger/engine manifest chain PASS; local vector search did not complete in this shell, so context retrieval is not claimed | **BLOCKED (partial evidence)** | [05-resource-to-verified-context-trace.md](05-resource-to-verified-context-trace.md) |
| LMS-10 | A then B live sessions available | switch course/account; query prior scope | history/context clear; B only | backend mock isolation passes; live session switch not executed | **BLOCKED** | `tests/test_runtime_query_authorization.py`; `lms-dlu-demo/verified_learning_ui.py` |

## Interpretation

The safe execution adds a strong metadata-and-manifest trace to LMS-09 and verifies fail-closed account behavior. It does not substitute for the required live REST/UI matrix. LMS-07 and LMS-08 are intentionally not started: they write or change lifecycle state and need the approved isolated-data plan in report 08.
