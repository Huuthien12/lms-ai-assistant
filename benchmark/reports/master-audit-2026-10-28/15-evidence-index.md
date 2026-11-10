# 15. Chỉ mục bằng chứng

**Mốc audit:** 2026-10-28 (Asia/Saigon)  
**Repository:** `D:\DeepTuTor-verified`  
**Git snapshot:** detached HEAD `e14a45a471b317ce998d44a7833982764e7ea353`  

## Quy ước

- **DIRECT:** đọc từ source/cấu hình/runtime hiện tại.
- **CURRENT TEST:** test chạy trong phiên audit trên working tree hiện tại.
- **HISTORICAL:** kết quả đã lưu; chỉ đúng cho snapshot được báo cáo.
- **CALCULATED:** tính từ metadata đã xác minh, không đọc payload nhạy cảm.
- **UNKNOWN/BLOCKED:** chưa đủ quyền, runtime hoặc isolation để xác nhận.

Không mục nào dưới đây chứa token, prompt, raw Moodle evidence, raw benchmark response hoặc dữ liệu cá nhân.

## Repository, Git và phạm vi

### E-001 — Git snapshot và trạng thái working tree

- **Loại:** DIRECT.
- **Lệnh:** `git rev-parse HEAD`, `git status --short`, `git diff --stat`.
- **Kết quả:** detached HEAD `e14a45a...`; 75 status entries (37 modified, 38 untracked); diff tracked 37 files, 2.500 insertions/376 deletions.
- **Ý nghĩa:** audit phản ánh working tree hậu thực nghiệm, không phải một commit sạch/tái lập được.

### E-002 — Inventory mã và test

- **Loại:** DIRECT/CALCULATED.
- **Nguồn:** `rg --files`; `pytest --collect-only -q`.
- **Kết quả:** 70 Python files ở các module ứng dụng, 746 Python files trong submodule DeepTutor, 68 test files, 1.269 tests collect được.

### E-003 — DeepTutor gitlink và hướng dẫn kiến trúc

- **Loại:** DIRECT.
- **Nguồn:** `.gitmodules`; `git ls-tree HEAD DeepTutor`; `DeepTutor/AGENTS.md`.
- **Kết quả:** gitlink `a6731a4e1ab018a24fcb99e358676a66d91540ee`, remote `https://github.com/Huuthien12/DeepTutor.git`. Git metadata của worktree submodule không đọc được do quyền, nên không đối chiếu dirty state bên trong.

### E-004 — Entrypoint UI thật và code legacy

- **Loại:** DIRECT.
- **Nguồn:** `lms-dlu-demo/app.py:50-52`, `lms-dlu-demo/verified_learning_ui.py:161`.
- **Kết quả:** `render_verified_learning(...)` rồi `st.stop()`; phần UI cũ phía sau là DEAD/LEGACY trong đường chạy hiện hành.

### E-005 — Launcher và runtime ports

- **Loại:** DIRECT runtime, read-only.
- **Nguồn:** `lms-dlu-demo/start_lms_groq.ps1`; `docker ps`; `Get-NetTCPConnection`.
- **Kết quả:** Moodle/MariaDB containers healthy; listeners 8088, 3306, 1433, 11434; không có listener 8001/8502 tại thời điểm audit.

## Moodle và tích hợp tài liệu

### E-010 — Personal-token trust boundary

- **Loại:** DIRECT.
- **Nguồn:** `deeptutor_integration/moodle_trust.py:49`, `:59`, `:68`, `:435`; `lms-dlu-demo/course_query_auth.py:47`.
- **Kết quả:** bearer token cá nhân; identity/course/enrollment lấy trực tiếp từ Moodle; reauthorization tại backend; download cùng origin, không redirect, kiểm tra size/MIME/PDF.

### E-011 — Moodle Docker

- **Loại:** DIRECT.
- **Nguồn:** `docker/moodle/compose.yml`; `docker ps`.
- **Kết quả:** Moodle build theo nhánh `MOODLE_405_STABLE`, MariaDB 10.11, loopback 8088, named volumes và healthchecks. Exact Moodle revision trong container UNKNOWN.

### E-012 — Normalization thực tế

- **Loại:** DIRECT.
- **Nguồn:** `deeptutor_integration/document_normalizer.py:63-66`; publication ledger metadata.
- **Kết quả:** PDF được MarkItDown chuyển sang Markdown; source/artifact SHA-256 được lưu. Cả 6 ACTIVE records ghi `markitdown-pdf-v1`.

### E-013 — Publication lifecycle/provenance

- **Loại:** DIRECT.
- **Nguồn:** `deeptutor_integration/verified_publication.py:19,31,78,89,125`; `moodle_ingestion_ledger.py:339`; `verified_context.py:87`.
- **Kết quả:** PENDING → ACTIVE; version/physical KB bất biến; supersede/delete; chunk manifest và hash được kiểm tra; course/document/version scope được ràng buộc.

### E-014 — Runtime publication inventory

- **Loại:** CALCULATED từ metadata cục bộ.
- **Nguồn:** `.deeptutor-runtime/ingestion-ledger-v2.json`, file names/sizes; không đọc nội dung tài liệu.
- **Kết quả:** 12 records: 6 ACTIVE, 6 FAILED; ACTIVE chia đều INT1339/INT2001 (3/3); 88 manifest chunk entries; 8 thư mục KB `vl-*`, tức có 2 physical KB không ACTIVE cần lifecycle cleanup có kiểm soát.

### E-015 — DeepTutor KB adapter và retrieval

- **Loại:** DIRECT.
- **Nguồn:** `deeptutor_integration/full_source_adapter.py:16,50,58`; `full_source_worker.py:10,34`; `adapter.py:103`.
- **Kết quả:** tạo KB qua DeepTutor CLI; worker load persisted LlamaIndex/docstore; truy xuất vector `similarity_top_k=5`; ứng dụng xác minh manifest/hash rồi chọn context tối đa theo budget.

### E-016 — Cấu hình KB/embedding

- **Loại:** DIRECT config.
- **Nguồn:** `DeepTutor/data/user/settings/llamaindex.json`, `model_catalog.json`.
- **Kết quả:** profile khai báo `hybrid`, top_k=5, chunk_size=512, overlap=50; embedding Ollama `nomic-embed-text:latest`, dimension 768. Lưu ý worker tích hợp hiện hành gọi vector retriever trực tiếp, nên không dùng hybrid query pipeline gốc.

## AI và tính năng học tập

### E-020 — Chat provider và fallback

- **Loại:** DIRECT.
- **Nguồn:** `backend/services/ai/demo_chat_provider.py:12`; `fallback_provider.py:34`; launcher Groq.
- **Kết quả:** demo cấu hình Groq `qwen/qwen3.8-27b` làm primary, Ollama optional fallback; provider thực tế được trả trong metadata; retry hữu hạn theo lỗi retryable.

### E-021 — Grounded AI Tutor

- **Loại:** DIRECT.
- **Nguồn:** `backend/services/ai/grounded_chat.py:48`; `verified_publication.py:89`; `verified_learning_router.py`.
- **Kết quả:** authorization → verified retrieval → evidence-only prompt → provider → output guard/citation projection. Missing evidence fail-closed. UI chỉ trình bày tên PDF duy nhất; provenance backend vẫn giữ.

### E-022 — Quiz candidate-first và lifecycle

- **Loại:** DIRECT.
- **Nguồn:** `backend/services/ai/quiz_service.py:764`; `lms-dlu-demo/learning_generation.py:73`; `quiz_lifecycle.py:47,52,168`; `verified_learning_router.py:276,330,335`.
- **Kết quả:** backend chọn answer candidates/IDs trước; model sinh stem/distractors; structural + deterministic grounding/semantic checks; all-or-nothing persistence; attempt/submit/review và owner/course checks.

### E-023 — Flashcard và tiến độ

- **Loại:** DIRECT.
- **Nguồn:** `backend/services/ai/flashcard_service.py:199`; `learning_generation.py:122`; `learning_evidence.py:40,145`; `verified_learning_repository.py:12`.
- **Kết quả:** grounded generation, persistence, review events và topic mastery; duplicate race đồng thời vẫn được đánh dấu `shortcut` trong router.

### E-024 — Provider error semantics

- **Loại:** DIRECT.
- **Nguồn:** provider/error adapters và verified routers.
- **Kết quả:** 422 là grounding/business rejection; 413 request too large; 429 rate limit; 502 provider failure. Không có retry vô hạn; learning schema retry tối đa một lần cho lỗi cấu trúc.

## Storage và bảo mật

### E-030 — Application data model

- **Loại:** DIRECT.
- **Nguồn:** `quiz_lifecycle.py`, `learning_evidence.py`, `verified_learning_repository.py`, `lms-dlu-demo/main.py`.
- **Kết quả:** SQL Server/pyodbc cho QuizDefinitions/Attempts/Answers, Flashcards/Reviews/LearningEvents/TopicMastery, VerifiedLearningArtifacts. Moodle dùng MariaDB riêng. Legacy Materials/ChatHistory tồn tại nhưng không phải đường verified UI chính.

### E-031 — CORS, secrets và quick-login

- **Loại:** DIRECT.
- **Nguồn:** `lms-dlu-demo/main.py:47`; `demo_quick_login.py`; `provision_demo_accounts.ps1`.
- **Kết quả:** explicit localhost allow-list; token không log; quick-login mặc định off; DPAPI current user; DACL chỉ user/SYSTEM/Administrators, inheritance disabled, không overwrite nếu thiếu `-Force`.

### E-032 — Content/network isolation

- **Loại:** DIRECT + tests.
- **Nguồn:** `moodle_trust.py`, `course_query_auth.py`, `verified_publication.py`; authorization and isolation tests.
- **Kết quả:** same-origin/no redirect download, live enrollment recheck, course/document/version validation và ownership checks ở backend. Ba-account live acceptance chưa hoàn thành.

## Tests và runtime

### E-040 — Current test collection

- **Loại:** CURRENT TEST.
- **Kết quả:** 1.269 tests collected, 3.08s; có cảnh báo destructor `pyreadline`, không làm collection fail.

### E-041 — Current focused passes

- **Loại:** CURRENT TEST.
- **Kết quả:** `test_moodle_trust.py` 19 passed; `test_document_normalizer.py` 9 passed + 3 subtests; focused quiz regression 2 passed/32 deselected.

### E-042 — Current blocked groups

- **Loại:** CURRENT TEST/BLOCKED.
- **Kết quả:** UI group 29 passed, 3 setup errors do sandbox temp atomic rename `WinError 5`; các nhóm auth/publication, AI và benchmark không kết thúc trong bounded run và bị dừng. Không tính là PASS/FAIL chức năng.

### E-043 — Historical data validator

- **Loại:** CURRENT TEST trên artifact lịch sử.
- **Kết quả:** 30 questions; 28 VERIFIED_ACTIVE, 2 NEEDS_MANUAL_REVIEW; 30 historical artifacts; 6 active sources; providers_called=0; PASS.

### E-044 — Demo acceptance lịch sử

- **Loại:** HISTORICAL.
- **Nguồn:** `benchmark/reports/deeptutor-moodle-demo-final-acceptance.md` và các quiz-fix reports.
- **Kết quả:** CONDITIONAL GO; ba DPAPI profiles MISSING CONFIG; có bằng chứng người dùng về ít nhất một INT1339 quiz/attempt/review HTTP 200, nhưng chưa có ma trận E2E ba tài khoản.

## Benchmark/nghiên cứu

### E-050 — Phạm vi official và subset cân bằng

- **Loại:** HISTORICAL/CALCULATED.
- **Nguồn:** official artifacts và final evaluation reports.
- **Kết quả:** kế hoạch 280 calls; thực tế 130 records (111 success/19 errors); subset cân bằng 80 records, 69 success, 11 provider errors; 32 success-success pairs; 8 câu × 2 điều kiện × 5 model.

### E-051 — AI-assisted evaluation

- **Loại:** HISTORICAL validated.
- **Nguồn:** final semantic review/agreement reports.
- **Kết quả:** 69/69 A và B; mean A=5.609/8, B=5.435/8, adjudicated=5.420/8; 29 adjudications. Đây là hai lượt AI review với procedural blinding, không phải hai giám khảo con người/OS isolation.

### E-052 — Paired RAG result

- **Loại:** HISTORICAL validated.
- **Kết quả:** 32 matched pairs; mean paired RAG − No-RAG = −1.000/8. Groundedness/citation của official subset UNVERIFIABLE vì không giữ selected evidence nguyên văn.

### E-053 — Strictness ablation/evidence coverage

- **Loại:** HISTORICAL diagnostic.
- **Nguồn:** `rag-strictness-ablation-results-r1.md`, `rag-evidence-coverage-and-readiness.md`.
- **Kết quả:** 8 responses/4 B-C pairs; Strict 4/4 full refusal, Flexible 0/4 full refusal; hai snapshot được audit thiếu evidence cần thiết. Không đủ bằng chứng kết luận retriever/FAISS sai.

## Đóng góp và tài liệu

### E-060 — Git authorship

- **Loại:** DIRECT Git history.
- **Kết quả:** shortlog HEAD: Huuthien12 85, Soriki 30, Hoang Binh Quan 15, Phuc Tho 9, Huu Thien 3, Nguyen Van Teo 3. Commit author không tự chứng minh toàn bộ công sức.

### E-061 — Vai trò/commit trọng yếu

- **Loại:** DIRECT Git + source.
- **Nguồn:** `docs/PHAN_CONG_NHOM.md`; commits `ef426c35`, `99522c07` (Quân); `40623b9b` và auth-policy commits (Thọ); `16c97743`, `83e8b6bc` và integration commits (Thiện/Huuthien/Soriki).
- **Kết quả:** khớp tương đối với phân công AI/Moodle/DeepTutor-integration, nhưng cần thành viên xác nhận pair-programming/AI-assisted work.

### E-062 — Thiếu artifact luận văn/slide/checklist

- **Loại:** DIRECT inventory.
- **Kết quả:** không tìm thấy `.docx`, `.pptx`, `.pdf` báo cáo/slide ngoài vùng dữ liệu; không có `Moodle_CongViec_CanLam.md`; không có ID `LMS-01..10` gốc. Traceability trong audit là taxonomy tái dựng và phải được giảng viên/nhóm xác nhận.

## Các điểm không thể xác minh

- Exact Moodle build revision trong container; dữ liệu role/enrollment của ba tài khoản demo.
- Dirty state bên trong submodule DeepTutor do quyền Git worktree.
- Cloud Groq/model availability và latency hiện tại (không gọi API theo ràng buộc).
- Full-suite tests trên môi trường không sandbox; current live E2E FastAPI/Streamlit.
- Nội dung raw PDF/index/benchmark payload, theo nguyên tắc tối thiểu dữ liệu.

