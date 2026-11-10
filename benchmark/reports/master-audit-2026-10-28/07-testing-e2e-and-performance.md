# 07. Testing, E2E và performance

## Test inventory

Current collection: **68 test files, 1.269 tests** [E-002](15-evidence-index.md#e-002--inventory-mã-và-test), [E-040](15-evidence-index.md#e-040--current-test-collection). Các nhóm gồm unit, router/API contract, Moodle trust, authorization, publication/ledger, retrieval/provenance, providers, grounded chat, Quiz/Flashcard, storage, UI helpers, benchmark validators và historical integrity.

Không cộng số test ở nhiều command thành tổng độc lập; 1.269 là collection snapshot duy nhất.

## Kết quả phiên audit

| Nhóm | Result | Evidence | Diễn giải |
|---|---|---|---|
| Moodle trust | 19 PASS | CURRENT TEST | verified path core |
| Document normalizer | 9 PASS + 3 subtests | CURRENT TEST | MarkItDown/hash behavior focused |
| Quiz focused regression | 2 PASS, 32 deselected | CURRENT TEST | selected candidate/batch cases only |
| UI group | 29 PASS, 3 setup errors | BLOCKED | temp atomic rename `WinError 5`, không phải assertion fail |
| auth/publication broad | không hoàn tất bounded run | BLOCKED | không tuyên bố PASS |
| AI broad | không hoàn tất bounded run | BLOCKED | không tuyên bố PASS |
| benchmark broad | không hoàn tất bounded run | BLOCKED | historical validator chạy riêng PASS |
| historical validator | PASS, 30/30 artifacts | CURRENT artifact validation | không gọi provider |

Chi tiết tại [E-041](15-evidence-index.md#e-041--current-focused-passes)–[E-043](15-evidence-index.md#e-043--historical-data-validator).

## E2E status

- Moodle/MariaDB runtime healthy nhưng FastAPI/Streamlit down tại audit [E-005](15-evidence-index.md#e-005--launcher-và-runtime-ports).
- Historical acceptance là CONDITIONAL GO; DPAPI profiles chưa cấu hình.
- Có user-observed INT1339 Quiz lifecycle thành công HTTP 200, nhưng không thay thế systematic E2E.
- Cloud calls bị cấm trong audit; provider E2E NOT TESTED.

## LMS-01–LMS-10 test matrix

Đây là taxonomy audit-defined vì không có checklist gốc.

| ID | Requirement | Source path | Offline status | Live status |
|---|---|---|---|---|
| LMS-01 | identity/auth | Moodle trust + `/auth/me` | VERIFIED PASS focused | NOT TESTED 3 profiles |
| LMS-02 | enrolled course allow-list | course authorizer | tests exist; broad BLOCKED | NOT TESTED |
| LMS-03 | discovery/download | Moodle trust/publication | VERIFIED PASS focused | NOT TESTED current |
| LMS-04 | normalize/index/version | normalizer/publication | normalizer PASS; validator PASS | HISTORICAL publication |
| LMS-05 | course/document isolation | scope/manifest | source + regressions; broad BLOCKED | live 403 NOT TESTED |
| LMS-06 | AI Tutor/citations | grounded chat/UI | tests exist; broad BLOCKED | NOT TESTED |
| LMS-07 | Quiz/Flashcard | learning services/repos | selected Quiz PASS | partial historical only |
| LMS-08 | update/delete/rollback | ledger lifecycle | tests exist; broad BLOCKED | NOT TESTED |
| LMS-09 | secrets/errors/CORS | provider/security helpers | regression inventory | browser/live NOT TESTED |
| LMS-10 | full demo acceptance | launcher/UI | N/A | CONDITIONAL/BLOCKED |

## Performance evidence

| Phase | State | Evidence/limit |
|---|---|---|
| Moodle API/download | UNMEASURED current | no safe telemetry dataset retained in audit |
| MarkItDown conversion | UNMEASURED | normalizer tests prove behavior, not latency |
| Index construction | UNMEASURED | KB sizes known, no timing |
| Retrieval | HISTORICAL/user-provided 7–22s in Quiz incidents | not controlled benchmark |
| Provider generation | MEASURED in historical benchmark | different workloads/models; not demo E2E |
| Total demo request | instrumentation IMPLEMENTED; UNMEASURED current | API/UI not running |
| Runtime storage | CALCULATED | `.deeptutor-runtime` 16 files/~228 KB; KB dirs sizes enumerated |
| Provider errors | MEASURED historical | official subset includes 11 provider errors; Quiz reports include 429/413 |

Không suy Groq nhanh hơn Ollama nếu chưa đo cùng request/hardware. Official benchmark latency không phải demo performance benchmark.

## Kế hoạch đo tối thiểu

Một acceptance run riêng, không nhập official benchmark, ghi metadata-only: correlation ID, course/document/version hashes, cache/reuse flag, download/normalize/index/retrieval/generation/total ms, provider actual/fallback/status, payload size bucket. Không log token/prompt/evidence. Đo first-sync và repeat-query riêng.

## Test gaps và false-positive risks

- Mock có thể PASS nhưng không phát hiện Moodle capability/config drift hoặc provider schema drift.
- Tests chỉ kiểm code path không chứng minh role/data fixtures thật.
- Historical PASS không tự áp dụng cho 75 dirty changes.
- Sandbox temp errors che phủ một phần integration suite; cần writable D: temp và bounded timeout.
- UI helper tests không thay browser/session E2E.

## Acceptance trước GO

1. Clean snapshot + dependency lock.
2. Full offline suite với `TEMP/TMP` writable riêng, machine-readable report.
3. Three-account live matrix, two courses, unauthorized course/document 403.
4. Chat evidence/citation; Quiz 2–3 questions submit/review; Flashcard review/mastery.
5. Provider failure fallback/message without stale result.

