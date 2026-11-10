# 02. Exact teacher requirements matrix

## A–E traceability

| Nhóm | Yêu cầu | Actual implementation/evidence | Status | Owner | Acceptance còn thiếu |
|---|---|---|---|---|---|
| A | Moodle version/self-hosted | Local Moodle 4.5.15 branch 405, Docker/MariaDB | VERIFIED | Thọ | screenshot/run manifest che secret |
| A | REST/token/service permissions | restricted services; personal credential + capability service | VERIFIED SOURCE/RUNTIME | Thọ | live token expiry/error test |
| A | plugin/customization limits | no `local/` custom dirs observed; no direct DB in app | PARTIAL | Thọ | full plugin inventory; Moodle trường policy |
| A | API vs direct DB | app uses REST; DB queried only by audit/read-only | VERIFIED | Thọ | document rationale |
| B | enrolled course list | `core_enrol_get_users_courses` | IMPLEMENTED | Thọ | compare A/B/L live allow-lists |
| B | ID/shortname/fullname | current INT1339/INT2001 metadata confirmed | VERIFIED RUNTIME | Thọ | UI screenshots |
| B | resource/course scope | `mod_resource_get_resources_by_courses`; canonical scope | IMPLEMENTED | Thọ/Thiện | live cross-course test |
| B | empty/no permission | fail-closed code; site course has 0 resource | PARTIAL | Thọ | UI empty state + live 403 |
| C | seven Moodle tables/prefix | all seven `mdl_*` tables exist | VERIFIED RUNTIME | Thọ | add conceptual schema to thesis |
| C | metadata vs file storage | source architecture distinguishes DB metadata/filedir | IMPLEMENTED/DOCUMENTED | Thọ | screenshot/diagram |
| C | secure file download | same-origin, no redirect, size/content checks | IMPLEMENTED | Thọ | live checksum/size capture |
| C | non-PDF | downloader + normalizer support DOCX/PPTX/MD by source | PARTIAL | Thọ/Thiện | one safe E2E non-PDF; do not claim active support yet |
| D | compare three strategies | on-demand/manual sync + persisted reuse selected | DOCUMENTED | Thiện | add explicit trade-off table |
| D | student select file → process | single-document sync exists; teacher-controlled sync UI is active design | IMPLEMENTED, UX differs | Thọ/Thiện | demonstrate exact actor/timing |
| D | cache/re-download | bytes re-downloaded on sync; dedup/index reuse after hashing | VERIFIED SOURCE | Thiện | first/repeat measurement; retention policy |
| D | update/version/scope | immutable version + ACTIVE replacement + manifest | IMPLEMENTED | Thiện | safe live update test |
| E | 2–3 courses | two teaching courses + site course; only two scoped courses | PARTIAL | Thọ | third course only if permission, otherwise document blocker |
| E | counts/latency/storage/errors | counts available; phase latency largely missing | PARTIAL | team | measured test sheet, n/conditions |
| E | AI output vs evidence | provenance deterministic; semantic audit limited | PARTIAL | Quân/Thiện | claim-evidence/human review sample |

## LMS-01…LMS-10 — exact meanings

| ID | Tình huống gốc | Source path/evidence | Trạng thái chính xác | Owner | Acceptance criteria |
|---|---|---|---|---|---|
| LMS-01 | Kết nối Moodle API | `MoodleRest.call`, site info; 19 focused tests | IMPLEMENTED / offline VERIFIED PASS | Thọ | live 200/error sanitized, no token |
| LMS-02 | Lấy danh sách môn sinh viên | `_courses`, live enrollment policy | IMPLEMENTED / live profile NOT VERIFIED | Thọ | A/B/L list equals Moodle enrollment |
| LMS-03 | Chọn môn A | resource discovery + canonical course scope | IMPLEMENTED / live UI NOT VERIFIED | Thọ | INT1339 view excludes INT2001 resources |
| LMS-04 | Tải PDF nguyên vẹn | streaming download, MIME/header/size, source SHA | IMPLEMENTED / end-byte proof PARTIAL | Thọ | one source size+SHA before/after |
| LMS-05 | Môn không tài liệu | empty discovery path; course row 1 has 0 resources | IMPLEMENTED / UI NOT VERIFIED | Thọ | empty-state screenshot/status, no tombstone on partial scan |
| LMS-06 | File không có quyền | discover/download reauthorization, stable ID | IMPLEMENTED / live 403 NOT VERIFIED | Thọ | unauthorized document/course returns safe 403 |
| LMS-07 | Tải cùng file lần hai | sync downloads bytes again; publication dedup/index reuse | **NO BYTE CACHE** / artifact reuse IMPLEMENTED | Thiện | record first/repeat download+normalize+index/reuse timings |
| LMS-08 | File nguồn thay đổi | source hash → new version → publish replacement | IMPLEMENTED / live update NOT VERIFIED | Thiện | new ACTIVE, old superseded; failure preserves old ACTIVE |
| LMS-09 | Chuyển file cho DeepTutor | single-document sync → normalize → CLI KB → manifest | IMPLEMENTED / single trace needed | Thiện | one resource ID/hash/version/KB/context chain |
| LMS-10 | Chuyển môn A→B không lẫn | course/document/version scope + UI state clear | IMPLEMENTED / live session test NOT VERIFIED | Thọ/Thiện | context cleared, B chunks only, A-only access rejected |

## API/function/permission table

| Function/endpoint | Input/output | Permission/trust | Active source | Error behavior | Status |
|---|---|---|---|---|---|
| `core_webservice_get_site_info` | token → site/user/functions | personal token | `moodle_trust.py:270` | fail closed | IMPLEMENTED |
| `core_enrol_get_users_courses` | user ID → courses | same verified user | `:304` | invalid/duplicate scope rejected | IMPLEMENTED |
| `mod_resource_get_resources_by_courses` | course ID → resources/contentfiles | restricted download service + course auth | `:372` | malformed/cross-course rejected | IMPLEMENTED |
| `core_enrol_get_enrolled_users_with_capability` | course/capability → evidence | separate restricted service | capability provider | unavailable denies sync | IMPLEMENTED/PARTIAL runtime role |
| pluginfile download | file URL + token → bytes | same origin/path, no redirect | `:460` | non-200/oversize/HTML/PDF mismatch rejected | IMPLEMENTED |

`core_course_get_contents` xuất hiện trong checklist/Word như tham khảo, nhưng active verified resource path hiện dùng `mod_resource_get_resources_by_courses`. Không dùng mã LMS cho AUTH/RAG/QUIZ/FLASH/SEC/BENCH.

## Metrics status

| Metric | Status |
|---|---|
| Moodle/course/resource counts | MEASURED runtime: 3 course rows, 19 resources |
| Active publications/chunks | CALCULATED metadata: 6 ACTIVE, 88 entries |
| Quiz E2E six-request time | HISTORICAL USER-SUPPLIED; raw unavailable |
| Download/normalize/index/reuse time | NOT MEASURED |
| First vs repeat cache saving | NOT MEASURED; byte cache absent |
| Download success/failure rate | NOT MEASURED systematically |
| Retrieval quality/citation correctness | PARTIAL/UNVERIFIABLE official |

