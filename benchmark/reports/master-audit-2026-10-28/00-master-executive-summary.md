# 00. Tổng hợp điều hành Master Audit

## Kết luận

**CONDITIONAL GO cho bảo vệ/demo.** Hệ thống đã vượt mức prototype giao diện: có trust boundary Moodle, immutable publication/version, verified retrieval, AI Tutor, Quiz/Flashcard có fail-closed grounding và storage. Tuy nhiên chưa đủ để tuyên bố “đã nghiệm thu toàn bộ”: FastAPI/Streamlit không chạy lúc audit, ba tài khoản demo chưa provision/kiểm thử chéo quyền, full-suite bị BLOCKED, và working tree chưa được khóa thành snapshot tái lập [E-001](15-evidence-index.md#e-001--git-snapshot-và-trạng-thái-working-tree), [E-005](15-evidence-index.md#e-005--launcher-và-runtime-ports), [E-042](15-evidence-index.md#e-042--current-blocked-groups), [E-044](15-evidence-index.md#e-044--demo-acceptance-lịch-sử).

## Mức hoàn thành theo trụ cột

| Trụ cột | Implementation | Verification | Nhận định |
|---|---|---|---|
| Moodle identity/enrollment/resource | IMPLEMENTED | Focused trust tests PASS; live 3-account NOT TESTED | Tốt về thiết kế, thiếu nghiệm thu vai trò |
| Ingestion/version/provenance | IMPLEMENTED | Normalizer + historical validator PASS | Có 2 physical KB orphan cần quản trị |
| DeepTutor integration | IMPLEMENTED/PARTIAL | Source/config verified | Dùng KB/CLI/LlamaIndex vector, không phải full agent runtime |
| AI Tutor | IMPLEMENTED | Unit/regression evidence; live current NOT TESTED | Grounded/fail-closed, cloud availability unknown |
| Quiz | IMPLEMENTED | Focused regressions PASS; một E2E lịch sử | Chưa chứng minh ổn định theo ma trận course/account |
| Flashcard/progress | IMPLEMENTED | Source/tests tồn tại; live E2E NOT TESTED | Race duplicate concurrent còn known shortcut |
| Security/course isolation | IMPLEMENTED | Source + offline tests; live 403 matrix chưa hoàn tất | Không được gọi là fully accepted |
| Benchmark | COMPLETED WITH REDUCED SCOPE | Artifact validators/reviews locked | 130/280 calls; primary paired subset 32 pairs |
| Demo | PARTIAL runtime readiness | Moodle/MariaDB healthy; API/UI down | Cần preflight và fallback plan |

## 15 câu trả lời bắt buộc

1. **Đã triển khai đến đâu?** Một vertical slice hoàn chỉnh Moodle → immutable KB → verified retrieval → AI/Quiz/Flashcard → SQL persistence/UI; còn thiếu nghiệm thu live/reproducible release.
2. **Chức năng hoạt động thật?** Moodle trust/download, MarkItDown normalization, publication lifecycle, vector retrieval, grounded chat, candidate-first Quiz, Flashcard/review đều có active call path [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary)–[E-023](15-evidence-index.md#e-023--flashcard-và-tiến-độ). Current focused tests chỉ xác nhận một phần [E-041](15-evidence-index.md#e-041--current-focused-passes).
3. **Những gì từng bị coi là thiếu nhưng đã có?** Backend authorization không chỉ ở UI; document version/hash/chunk manifest; lecturer sync; DPAPI quick login; Quiz attempt/review; progress storage; explicit CORS; MarkItDown thực sự dùng trong ACTIVE publications.
4. **DeepTutor đúng đến đâu?** Tích hợp đúng một subset có giá trị: CLI/KB persistence và LlamaIndex nodes. Demo không chạy agent loop, dynamic memory hay native hybrid query; phải trình bày trung thực [E-015](15-evidence-index.md#e-015--deeptutor-kb-adapter-và-retrieval), [E-016](15-evidence-index.md#e-016--cấu-hình-kbembedding).
5. **Moodle data đi thế nào?** Personal token → REST course/resource → same-origin PDF bytes → MarkItDown Markdown → hash/version/manifest → physical KB → verified chunks → provider/UI [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary)–[E-014](15-evidence-index.md#e-014--runtime-publication-inventory).
6. **Chứng minh course/document/version?** Enrollment reauthorization, canonical scope, ledger ACTIVE record, physical KB/version ID, source_ref, source/artifact/chunk hashes và manifest verification.
7. **Độ tin cậy AI features?** Chat/Quiz fail-closed tốt về kiến trúc; Quiz có historical success nhưng chưa ổn định đủ; Flashcard live acceptance thiếu. Không tuyên bố accuracy ngoài benchmark.
8. **Bảo mật đã/chưa test?** Same-origin download, enrollment/course scope, DPAPI/CORS có source/tests; cross-account live 403, account switching và role matrix chưa nghiệm thu hiện tại.
9. **Benchmark nào trình bày được?** 80 balanced records/69 success/32 matched pairs; adjudicated mean 5.420/8; paired RAG−No-RAG −1.000/8. Phải nói rõ 130/280 và AI-assisted review [E-050](15-evidence-index.md#e-050--phạm-vi-official-và-subset-cân-bằng)–[E-053](15-evidence-index.md#e-053--strictness-ablationevidence-coverage).
10. **Đóng góp thực?** Nhóm xây Moodle trust/publication/provenance, adapter DeepTutor, verified retrieval, providers, grounded learning workflows, storage/UI/test/benchmark; không nhận upstream DeepTutor/Moodle/MarkItDown/LlamaIndex/Groq là sản phẩm nhóm.
11. **Nội dung báo cáo còn thiếu?** Phân biệt upstream-vs-used, immutable publication, deterministic verification, reduced benchmark scope, AI-review limitations, dirty snapshot và live acceptance gaps.
12. **Yêu cầu cô chưa đáp ứng?** Không có checklist gốc để khẳng định tuyệt đối; theo taxonomy tái dựng, thiếu live role matrix, current full-suite, exact release snapshot, measured E2E/cache performance và screenshot evidence.
13. **Việc tối thiểu trước bảo vệ?** Khóa clean release; provision/test 3 accounts; chạy bounded suite ngoài sandbox; smoke demo 2 course + 403 + Quiz/Flashcard; chụp màn hình; rehearsal và offline fallback.
14. **Ai giải thích gì?** Quân: provider/candidate-first/benchmark; Thọ: Moodle trust/REST/download/roles; Thiện: DeepTutor adapter/publication/retrieval/provenance/integration. Chi tiết ở file 10 và 16.
15. **Final:** CONDITIONAL GO, không NO-GO vì core path đã implemented; chưa GO vì thiếu bằng chứng acceptance hiện tại.

## Những phát hiện cần hành động

- **P1:** khóa source hiện tại thành commit/tag/release manifest; 75 changes làm suy yếu reproducibility.
- **P1:** hoàn tất E2E ba tài khoản và cross-course 403; hiện MISSING CONFIG.
- **P1:** chạy full offline suite ở writable temp ngoài sandbox, lưu machine-readable result.
- **P1:** đồng bộ luận văn/slide với kiến trúc thật và reduced benchmark; artifact DOCX/PPTX chưa có trong repo.
- **P2:** công cụ inventory/cleanup physical KB orphan theo lifecycle an toàn; không xóa thủ công.
- **P2:** đo MarkItDown/index/retrieval/LLM/E2E và cache hit/miss theo phase.

## Bộ báo cáo

Các báo cáo `01`–`16` trong thư mục này là một bộ thống nhất. Bằng chứng không lặp lại được tham chiếu về [15-evidence-index.md](15-evidence-index.md); backlog tại [13-risk-register-and-prioritized-backlog.md](13-risk-register-and-prioritized-backlog.md).

