# 12. Final evidence index

## Quy ước

- **DIRECT SOURCE/RUNTIME:** đọc từ mã, cấu hình hoặc runtime hiện hành.
- **CURRENT TEST:** chạy trên working tree trong Master Audit ngày 28/10/2026.
- **HISTORICAL FILE:** artifact được lưu trong repository.
- **HISTORICAL USER-SUPPLIED:** người dùng cung cấp số liệu nhưng raw file không có để đối chiếu.
- **CALCULATED:** tính từ metadata/record IDs, không đọc hoặc công bố payload nhạy cảm.
- **NOT VERIFIED:** chưa đủ file, quyền hoặc phép đo.

## Input bổ sung

### FR-001 — Checklist giảng viên ngày 28/10

- **File:** `audit-inputs/Moodle_CongViec_CanLam.md`.
- **Loại:** DIRECT DOCUMENT.
- **Nội dung:** yêu cầu A–E và định nghĩa chuẩn LMS-01…LMS-10. File ghi rõ đây là kế hoạch, chưa tự đánh dấu testcase nào PASS.

### FR-002 — Báo cáo Word hiện tại

- **File:** `audit-inputs/Bao_cao_do_an_DeepTutor_Moodle_bo_sung_ky_thuat_theo_mau.docx`.
- **Loại:** DIRECT DOCUMENT.
- **Bằng chứng layout:** Microsoft Word read-only báo 53 trang; nội dung được xuất PDF tạm để map trang. 11 chương, 8 media objects.

### FR-003 — Slide hiện tại

- **File:** `audit-inputs/Slide_bao_ve_DeepTutor_Moodle_truc_quan_so_lieu_thuc_te.pptx`.
- **Loại:** DIRECT DOCUMENT.
- **Bằng chứng:** 29 slide, 6 media objects; xuất PDF read-only và kiểm tra trực quan các slide 1, 5, 11, 17, 20, 21, 24, 29.

### FR-004 — Báo cáo đối chiếu

- **File:** `audit-inputs/Doi_chieu_Master_Audit_17_bao_cao_voi_yeu_cau_co.md`.
- **Loại:** DIRECT DOCUMENT.
- **Nội dung:** nêu sáu hiệu chỉnh: LMS mapping, thiếu redline DOCX/PPTX, E2E 6/6, cache semantics, benchmark lineage và KB non-ACTIVE.

### FR-005 — Mẫu đồ án trường

- **File:** `audit-inputs/Mau do an_tieu luan.pdf`.
- **Loại:** DIRECT DOCUMENT.
- **Bằng chứng:** 106 trang; bìa 1, nhận xét 2, đề cương 3–5, cảm ơn 6, mục lục 7–8, danh mục hình 9–10, bảng 11–13, mở đầu 14, lý thuyết 15–25, phân tích/use case 26–49, CSDL 50–63, xây dựng/ảnh/code 64–103, kết luận 104, tham khảo 105, phụ lục phân công 106.

## Moodle runtime và source

### FR-010 — Moodle version, prefix và bảng

- **Loại:** DIRECT RUNTIME, read-only từ container.
- **Kết quả:** Moodle `4.5.15 (Build: 20261005)`, version `2024100715`, branch `405`, prefix `mdl_`.
- **Bảy bảng tồn tại:** `mdl_course`, `mdl_user`, `mdl_enrol`, `mdl_user_enrolments`, `mdl_course_modules`, `mdl_resource`, `mdl_files`.

### FR-011 — Moodle inventory tổng hợp

- **Loại:** DIRECT RUNTIME/CALCULATED; không đọc PII.
- **Kết quả:** 3 course rows: site course `DeepTutor` có 0 resource; INT1339 có 15; INT2001 có 4. Tổng 19 resource, 118 file rows, 6 enrol rows, 10 user-enrolment rows.

### FR-012 — External services/plugins

- **Loại:** DIRECT RUNTIME.
- **Kết quả:** các service restricted/enabled gồm `DeepTutor Capability Evidence` với `core_enrol_get_enrolled_users_with_capability`, `DeepTutor Moodle REST` và `DeepTutor Personal Credentials` với `mod_resource_get_resources_by_courses`; download enabled cho hai service sau. Không thấy thư mục custom plugin dưới `local/`; đây không phải inventory toàn bộ plugin types.

### FR-013 — Personal trust/API path

- **Loại:** DIRECT SOURCE.
- **Nguồn:** `deeptutor_integration/moodle_trust.py:270-324,372-440`.
- **Kết quả:** `core_webservice_get_site_info`, `core_enrol_get_users_courses`, `mod_resource_get_resources_by_courses`; stable document ID; same-origin file URL.

### FR-014 — Download/sync/cache truth

- **Loại:** DIRECT SOURCE.
- **Nguồn:** `moodle_trust.py:442-501`; `moodle_publication.py:23-56`; `verified_publication.py:31-76`.
- **Kết quả:** full-course sync downloads every discovered resource before lifecycle comparison; single-document sync downloads selected bytes; dedup happens only after source/artifact hash. Không có HTTP byte-download cache, TTL/LRU. KB/publication reuse is artifact/index reuse.

### FR-015 — Document formats

- **Loại:** DIRECT SOURCE.
- **Nguồn:** `document_normalizer.py:18-50,63-101`; `moodle_trust.py:480-501`.
- **Kết quả:** normalizer supports PDF, DOCX, PPTX, Markdown; downloader performs PDF magic-header check only for `.pdf`. Active publications audited are PDF/MarkItDown. Non-PDF Moodle→publication E2E NOT VERIFIED.

## DeepTutor/retrieval/provenance

### FR-020 — DeepTutor revision and config

- **Loại:** DIRECT SOURCE/CONFIG.
- **Nguồn:** gitlink `a6731a4e1ab018a24fcb99e358676a66d91540ee`; `DeepTutor/data/user/settings/llamaindex.json`; `model_catalog.json`.
- **Kết quả:** config says hybrid/top_k 5/chunk 512/overlap 50; embedding `nomic-embed-text:latest`, dimension 768, Ollama `/api/embed`.

### FR-021 — Actual retrieval worker

- **Loại:** DIRECT SOURCE.
- **Nguồn:** `deeptutor_integration/full_source_worker.py:10-46`.
- **Kết quả:** `index.as_retriever(similarity_top_k=5)` — vector-only in active integration; no native hybrid fusion/agent synthesis.

### FR-022 — Publication/provenance

- **Loại:** DIRECT SOURCE + metadata.
- **Nguồn:** `verified_publication.py:31-143`; `verified_context.py`; ledger metadata.
- **Kết quả:** 12 ledger records: 6 ACTIVE/6 FAILED, 88 manifest entries, 8 physical `vl-*` dirs. Hai dirs không được ACTIVE tham chiếu; chưa chứng minh là safe-to-delete orphan.

### FR-023 — Active path vs upstream

- **Loại:** DIRECT SOURCE.
- **Nguồn:** `DeepTutor/AGENTS.md`, adapter/worker, `lms-dlu-demo/app.py:50-52`.
- **Kết quả:** demo uses DeepTutor CLI/KB/LlamaIndex subset; not full agent loop, Dynamic Personal Memory, native frontend or multi-engine RAG. Streamlit verified UI runs before `st.stop()`; later UI code is legacy/dead.

## Tests và E2E

### FR-030 — Current test evidence

- **Loại:** CURRENT TEST từ Master Audit.
- **Kết quả:** 1,269 tests collected; Moodle trust 19 PASS; normalizer 9 PASS + 3 subtests; selected Quiz regression 2 PASS. UI group 29 PASS/3 setup errors due sandbox atomic rename; broad groups BLOCKED—not PASS.

### FR-031 — Quiz E2E 27/10

- **Loại:** HISTORICAL USER-SUPPLIED LOG — RAW FILE UNAVAILABLE.
- **Search:** sáu correlation IDs không xuất hiện trong repository; không tìm thấy raw FastAPI log.
- **Thông tin được cung cấp:** PID 35124, six Quiz HTTP 200, structural/semantic/persistence/artifact persistence PASS; E2E ms lần lượt 25,984; 13,531; 13,016; 12,344; 10,578; 10,422. Attempt/submit/review có HTTP 200; Flashcard INT2001 success; INT1339 fail sau structural validation.

## Benchmark lineage

### FR-040 — Official run và balanced subset

- **Loại:** DIRECT ARTIFACT/CALCULATED.
- **Nguồn:** `benchmark/runs-v2/official-verified-28-r1/**/*.jsonl`; `official-verified-28-r1-narrowed-audit.md`; `build_official_subset_scoring.py`.
- **Kết quả:** official run 130 records = 111 success + 19 errors. Balanced subset chọn question 01–04 mỗi course và mọi 5 model × 2 conditions: 80 records = 69 success + 11 errors; 80 unique target tuples; 32 paired success-success.

### FR-041 — Official 40-record phase

- **Loại:** DIRECT ARTIFACT/CALCULATED.
- **Nguồn:** `official-verified-28-r1-technical-summary.md`.
- **Kết quả:** 40 records = q01–02 của cả hai courses × 5 models × 2 conditions; 33 success/7 errors/16 pairs. Tất cả 40 target records nằm trong balanced 80 của cùng `official-verified-28-r1`; không phải dataset độc lập.

### FR-042 — Pilot relationship

- **Loại:** DIRECT ARTIFACT/CALCULATED.
- **Kết quả:** nhiều run `pilot-*` có target tuples trùng với official subset (ví dụ `pilot-studentb-both-r1` 16/16), nhưng `run_id` khác và không có JSON line hash nào trùng official. Schema không có `record_id`; identity đáng tin là run ID + target tuple + artifact hash/line hash.

### FR-043 — Final evaluation

- **Loại:** HISTORICAL VALIDATED.
- **Nguồn:** `ai-assisted-evaluation-final.md`, `.audit.json`.
- **Kết quả:** 69 reviewed responses, 32 pairs, adjudicated mean 5.420/8, paired RAG−No-RAG −1.000/8. Groundedness/citation UNVERIFIABLE; reviewers are AI-assisted/procedurally blinded, not independent humans.

## Word/slide corrections

### FR-050 — Word page claims needing correction

- **Trang 10, 17, 29, 38, 46:** embedding/chunk/top_k marked default/unknown; runtime config is now verified in FR-020/021.
- **Trang 25–27:** describes legacy/reference `MoodleAdapter`/`core_course_get_contents`; active verified path is FR-013.
- **Trang 42–45:** labels 80 as Pilot and 40 as separate official phase; corrected by FR-040/041.
- **Trang 39–42:** raw E2E log language must be downgraded to historical user-supplied because raw file unavailable.

### FR-051 — Slide corrections

- **Slide 20/21/27/29:** Pilot label and separation from official 40 are incorrect; use official narrowed subset lineage.
- **Slide 17/18:** retain values but label historical user-supplied/raw unavailable.
- **Slide 23:** active Moodle source map should point to `moodle_trust.py`/`MoodlePublicationAdapter`, not only legacy `MoodleAdapter`.
- **Slide 28:** embedding/top_k no longer unknown; cross-course and human Quiz review remain outstanding.

## Git/contribution

### FR-060 — Git evidence

- **Loại:** DIRECT GIT from Master Audit.
- **Kết quả:** detached root HEAD `e14a45a...`; dirty working tree; shortlog and selected commits support role alignment but do not prove full effort. Selected commits: Quân `ef426c35`, `99522c07`; Thọ `40623b9b` plus auth work; Thiện/integration aliases `16c97743`, `83e8b6bc`.

