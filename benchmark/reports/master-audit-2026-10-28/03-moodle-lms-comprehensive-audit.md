# 03. Moodle/LMS comprehensive audit

## Deployment và nguồn dữ liệu

Moodle local chạy Docker, build theo nhánh `MOODLE_405_STABLE`, MariaDB 10.11 và bind loopback 8088; cả hai container healthy tại audit [E-011](15-evidence-index.md#e-011--moodle-docker). Exact revision/build number và dữ liệu role/enrollment live chưa được đọc nên UNKNOWN. Đây là Moodle do nhóm triển khai local, không phải Moodle trường.

```mermaid
flowchart LR
  L[Lecturer uploads/updates resource] --> M[(Moodle + MariaDB/file storage)]
  S[Student personal token] --> REST[Moodle REST]
  REST --> E[Live identity/enrollment]
  REST --> D[Resource discovery/download]
  D --> P[Verified publication]
  P --> AI[AI Tutor / Quiz / Flashcard]
```

## API thực tế

| Function | Method/parameters | Trust/role | Call path | Evidence/status | Limitation |
|---|---|---|---|---|---|
| `core_webservice_get_site_info` | POST form + personal token | identity | `MoodleRest.call` | IMPLEMENTED, tests PASS | live 3 profiles not tested |
| `core_enrol_get_users_courses` | user id | enrolled student/teacher | trust/authorizer | IMPLEMENTED | exact role matrix unknown |
| `mod_resource_get_resources_by_courses` | course IDs | enrolled access | discovery/sync | IMPLEMENTED | only resource module/PDF path audited |
| `core_enrol_get_enrolled_users_with_capability` | course + capability | lecturer sync | lecturer service-token path | IMPLEMENTED/PARTIAL | needs separate service config |
| Moodle file endpoint | authenticated streaming GET | same authorized course/resource | `download` | IMPLEMENTED, hardened | remote Moodle certificate/proxy not tested |

`MoodleAdapter` còn có timeline-course path cho legacy/internal readiness; verified UI dùng `MoodlePublicationAdapter` và personal-token trust. Không dùng direct MariaDB queries cho nghiệp vụ [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary).

## Authentication, enrollment và authorization

- UI nhận token dạng password/session; backend gọi `/auth/me` để xác minh.
- Mỗi request nhạy cảm reauthorizes enrollment/course ở backend; không dựa vào course ID/UI/CORS.
- Student chỉ query course nằm trong live enrollment; resource phải thuộc course/scope.
- Lecturer sync cần capability `moodle/course:manageactivities`; không suy từ label UI.
- Service token riêng chỉ phục vụ lecturer capability/discovery khi cấu hình; không thay personal identity.

## Resource/upload/update/delete flow

- Lecturer upload/update/delete diễn ra trong Moodle chuẩn.
- App discovery theo demand/manual sync, không polling tự động.
- Download kiểm tra same origin/path, không redirect, size/empty/HTML/PDF/MIME/header.
- Source hash + normalizer fingerprint tạo version; nội dung không đổi được deduplicate/reuse.
- Update tạo version/physical KB mới, sau đó atomic activate và supersede version cũ.
- Delete publication app-side có lifecycle; không chứng minh Moodle delete webhook/scheduled automatic propagation.

## Cache/reuse

| Cơ chế | Key | Hit/miss | TTL/eviction |
|---|---|---|---|
| Publication dedup | course/document/source hash/artifact hash/normalizer | Reuse ACTIVE version khi giống | Không TTL; lifecycle/version driven |
| KB reuse | physical KB per immutable version | Reuse ACTIVE persisted index | Không TTL; supersede/delete policy |
| Auth/course | Không có generic TTL cache trong active authorizer | Live REST check | N/A |
| Answer/retrieval | Không thấy generic result cache | mỗi request retrieval/provider | N/A |

Do đó không nên tuyên bố có cache TTL/LRU. Kiến trúc ưu tiên consistency hơn giảm Moodle calls.

## Edge cases

| Trường hợp | Handling | Verification |
|---|---|---|
| file không tồn tại/không còn authorized | fail closed | source/tests |
| môn trống | empty document state | source; live NOT TESTED |
| không đủ quyền | backend 403/auth error | source/tests; live 3-account NOT TESTED |
| cross-course document ID | course/resource binding rejects | source/tests |
| file không phải PDF/HTML login page | MIME/header/content checks reject | source/tests |
| resource updated | new immutable version, old superseded after success | source/historical validator |
| publication failure | old ACTIVE retained, failed record | source + 6 FAILED metadata |

## Khả năng dùng Moodle trường

Thiết kế REST/token/same-origin có thể chuyển sang Moodle trường nếu quản trị cấp external service/functions/capabilities và outbound certificate/proxy được cấu hình. Chưa có bằng chứng tương thích SSO, policy token, rate limits, plugin restrictions hoặc DPA của trường; trạng thái **PARTIAL/UNKNOWN**, không “drop-in ready”.

## Findings

- **LMS-M01 (P1):** thiếu `Moodle_CongViec_CanLam.md`; traceability gốc không thể chứng minh [E-062](15-evidence-index.md#e-062--thiếu-artifact-luận-vănslidechecklist).
- **LMS-M02 (P1):** chưa E2E ba role/profile và live cross-course 403.
- **LMS-M03 (P1):** exact Moodle build/config external-service/capability chưa snapshot.
- **LMS-M04 (P2):** không có automatic change detection/webhook; manual/on-demand sync là thiết kế hiện tại.
- **LMS-M05 (P2):** chưa đo Moodle/download latency và empty/large-course behavior.

