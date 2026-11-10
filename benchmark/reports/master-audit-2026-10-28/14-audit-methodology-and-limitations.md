# 14. Phương pháp và giới hạn audit

## Thiết kế ba giai đoạn

1. **Inventory:** khóa Git snapshot, module/entrypoint, test inventory, report inventory, runtime ports và publication metadata.
2. **Deep audit:** chỉ theo các đường thực thi active: verified Streamlit → FastAPI → Moodle trust/publication/retrieval → AI/storage; DeepTutor upstream được tách khỏi phần thực dùng.
3. **Synthesis:** dùng một evidence index chung, lập traceability/risk/readiness; không đọc lại toàn repo cho từng báo cáo.

Phương pháp này thực hiện đúng nguyên tắc “source-first” và giảm chi phí/context. Source map chung nằm ở [evidence index](15-evidence-index.md).

## Kỹ thuật kiểm tra

- `rg --files`, `rg` theo class/function/caller; `.codegraph/` không tồn tại nên không dùng CodeGraph.
- Git read-only: HEAD, tree, diff stat, shortlog, selected commits.
- Đọc cấu hình, schema và metadata; không đọc toàn bộ raw PDF, vector index, raw response/log.
- Runtime read-only: Docker status và listening ports.
- Offline tests có bounded execution; không gọi Moodle/LLM/retrieval live và không thay state.
- Mọi kết luận dùng trạng thái IMPLEMENTED/PARTIAL/NOT IMPLEMENTED/UNKNOWN/DEAD-LEGACY và trạng thái test độc lập.

## Snapshot và khả năng tái lập

Audit tại detached HEAD `e14a45a...`, nhưng working tree có 75 thay đổi [E-001](15-evidence-index.md#e-001--git-snapshot-và-trạng-thái-working-tree). Vì vậy line/file evidence là bằng chứng của working tree ngày audit, không bảo đảm tái lập chỉ bằng checkout HEAD. Submodule git metadata bị chặn quyền [E-003](15-evidence-index.md#e-003--deeptutor-gitlink-và-hướng-dẫn-kiến-trúc).

## Giới hạn có chủ đích

- Không gọi Groq/Gemini/OpenRouter/Moodle, không re-index, không ghi DB/ledger/KB.
- Không mở raw datasets, PDFs, logs hoặc index toàn bộ; chỉ dùng metadata/hashes/statistics.
- Không chạy tests khi isolation/state-write không chắc chắn.
- Không có báo cáo/slide DOCX/PPTX để audit theo trang; chỉ lập gap theo source/report Markdown [E-062](15-evidence-index.md#e-062--thiếu-artifact-luận-vănslidechecklist).
- `Moodle_CongViec_CanLam.md` và ID LMS-01..10 gốc không có; file 11 dùng taxonomy audit-defined, không giả nhận đó là checklist nguyên bản.
- Không xác minh pháp lý quyền chia sẻ cloud; chỉ ghi nhận quyền do người dùng xác nhận.

## Diễn giải test

- **VERIFIED PASS:** chạy thành công trên working tree này.
- **VERIFIED FAIL:** assertion/functionality fail có thể tái hiện.
- **BLOCKED:** hạ tầng/sandbox/timeout ngăn kết luận.
- **HISTORICAL PASS:** artifact cũ, không tự động áp dụng cho source hiện tại.
- **NOT TESTED:** chưa chạy hoặc test có thể gây tác dụng phụ.

Full-suite không được tuyên bố PASS: chỉ các nhóm focused ở [E-041](15-evidence-index.md#e-041--current-focused-passes) là current PASS; các nhóm ở [E-042](15-evidence-index.md#e-042--current-blocked-groups) là BLOCKED.

## Tiêu chí ưu tiên

- **P0:** chặn mục tiêu/bảo mật bắt buộc.
- **P1:** thiếu bằng chứng nghiệm thu, báo cáo sai source, hoặc thực nghiệm quan trọng.
- **P2:** cải thiện chất lượng/hiệu năng/UX.

Audit không phát hiện P0 đã được chứng minh trong đường active. CONDITIONAL GO chủ yếu do P1 về reproducibility và live acceptance.

