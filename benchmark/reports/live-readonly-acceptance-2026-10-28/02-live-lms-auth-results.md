# 02. Live LMS and authentication results

Git HEAD: `e14a45a471b317ce998d44a7833982764e7ea353`. Execution environment: Windows `ACER\\sorik`; Moodle 8088 unavailable; FastAPI 8001 unavailable; no token, PII, prompt, or document text was recorded.

| Testcase | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence |
|---|---|---|---|---|---|---|
| AUTH-01 Student A | Moodle + FastAPI running; usable profile | `/auth/me` | alias/role plus HTTP status | prerequisites unavailable | **BLOCKED** | [01-runtime-and-operator-readiness.md](01-runtime-and-operator-readiness.md) |
| AUTH-01 Student B | same | `/auth/me` | alias/role plus HTTP status | prerequisites unavailable | **BLOCKED** | same |
| AUTH-01 Teacher L | same | `/auth/me` | alias/role plus HTTP status | prerequisites unavailable | **BLOCKED** | same |
| LMS-01 | Moodle REST reachable | application-mediated site/identity call | sanitized success or safe failure | Moodle/Docker unavailable | **BLOCKED** | port/Docker probe |
| LMS-02 | AUTH-01 pass | compare enrolled courses for A/B/L | exact allow-lists | not runnable | **BLOCKED** | `deeptutor_integration/moodle_trust.py` |
| LMS-03 | A enrolled in INT1339 | resource list through application | INT1339 resources only | not runnable | **BLOCKED** | `mod_resource_get_resources_by_courses` path |
| LMS-05 | account authorized for empty course | course/resource view | explicit empty state | not runnable | **BLOCKED** | reconciliation FR-011 |

No request was sent to Moodle because its endpoint was not listening. No PASS is inferred from code or protected-profile metadata.
