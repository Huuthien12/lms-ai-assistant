# 11. Traceability yêu cầu giảng viên

## Cảnh báo nguồn

Không tìm thấy `Moodle_CongViec_CanLam.md` hoặc danh sách ID LMS-01..10 nguyên bản [E-062](15-evidence-index.md#e-062--thiếu-artifact-luận-vănslidechecklist). Vì vậy LMS-01..10 dưới đây là **taxonomy do audit tái dựng** từ yêu cầu Master Audit, SRS/source và mục tiêu đề tài. Nhóm/giảng viên cần xác nhận mapping; không được trình bày như checklist gốc.

## Ma trận LMS-01–LMS-10

| ID | Yêu cầu tái dựng | Actual implementation | Status | Test status | Gap/acceptance |
|---|---|---|---|---|---|
| LMS-01 | Xác thực Moodle/identity | personal bearer token, site info, `/auth/me` | IMPLEMENTED | Moodle trust focused PASS | live A/B/L identity |
| LMS-02 | Lấy course/enrollment/role | live enrolled courses; lecturer capability path | IMPLEMENTED/PARTIAL role | source/tests; live NOT TESTED | role/course matrix screenshot |
| LMS-03 | Discovery/download tài liệu | resource REST + same-origin secure PDF download | IMPLEMENTED | focused trust PASS | live empty/missing/non-PDF cases |
| LMS-04 | Chuẩn hóa/index dữ liệu | MarkItDown → immutable Markdown → DeepTutor KB | IMPLEMENTED | normalizer PASS; validator PASS | measured fidelity/sample + timing |
| LMS-05 | Phân quyền course/document | canonical scope, reauth, manifest/version checks | IMPLEMENTED | offline evidence; broad BLOCKED | live cross-course 403 |
| LMS-06 | AI Tutor có căn cứ/nguồn | verified retrieval, strict prompt, guard, PDF references | IMPLEMENTED | tests exist; current broad BLOCKED | one live success + no-evidence case |
| LMS-07 | Quiz/Flashcard học tập | candidate-first Quiz, attempt/review; grounded flashcards/progress | IMPLEMENTED/PARTIAL acceptance | focused Quiz PASS | systematic E2E both courses |
| LMS-08 | Update/delete/version/rollback | PENDING/ACTIVE/FAILED/SUPERSEDED/DELETED | IMPLEMENTED | historical validator PASS | live update/delete; orphan policy |
| LMS-09 | Secrets/errors/CORS/security | DPAPI, explicit CORS, redaction, error mappings | IMPLEMENTED | component tests/historical | profiles + browser/provider failure E2E |
| LMS-10 | Demo/research evidence | Streamlit/FastAPI launcher, reports, reduced benchmark | PARTIAL | CONDITIONAL GO | clean release + full acceptance |

## Trace theo nghiệp vụ cô thường yêu cầu

| Requirement | Implementation/evidence | Verdict |
|---|---|---|
| Moodle local + DB | Docker Moodle/MariaDB healthy [E-011](15-evidence-index.md#e-011--moodle-docker) | IMPLEMENTED |
| student/lecturer, enrollment, role | trust/capability code | PARTIAL: live roles unknown |
| REST user/course/resource/file | real call paths [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary) | IMPLEMENTED |
| lecturer upload/update/delete | standard Moodle UI + on-demand resync | PARTIAL: no automatic event sync |
| course/document selection | verified UI + backend scope | IMPLEMENTED |
| PDF validation/hash | MIME/header/source hash | IMPLEMENTED |
| empty/missing/no-permission/non-PDF | fail-closed paths | IMPLEMENTED; live cases not all tested |
| course A/B isolation | canonical scope | IMPLEMENTED; current live NOT TESTED |
| reuse/cache | content/version dedup + KB reuse | IMPLEMENTED, no TTL cache |
| source/version/citation | manifest/hash/source refs; UI file names | IMPLEMENTED |
| Moodle trường future | REST architecture portable in principle | UNKNOWN external policy/config |

## Những thứ từng bị coi thiếu nhưng thực tế đã có

1. Backend course/document authorization, không chỉ frontend.
2. Actual MarkItDown in ACTIVE publications, không chỉ dependency.
3. Immutable versioned KB, manifest/chunk hashes và rollback.
4. Lecturer resource sync/capability path.
5. Quiz attempt/submit/review và Flashcard review/mastery storage.
6. DPAPI quick-login với restricted DACL.
7. Explicit CORS và sanitized provider/error metadata.

## Những yêu cầu thực sự chưa được nghiệm thu

- Ba profile thật và role/enrollment matrix.
- Live unauthorized course/document 403 và account-switch isolation.
- Live update/delete/resync lifecycle.
- Flashcard E2E; systematic Quiz 1/2/3 across both courses.
- Exact Moodle build/external-service snapshot.
- Performance/cache measurements.
- Checklist gốc được giảng viên xác nhận.

## Kết luận traceability

Không có bằng chứng phải xây lại ingestion hoặc authorization. Khoảng trống chính là **acceptance evidence và documentation**, không phải thiếu toàn bộ chức năng. Status LMS-01..10 chỉ được nâng lên VERIFIED PASS sau khi hoàn tất tiêu chí ở cột cuối.

