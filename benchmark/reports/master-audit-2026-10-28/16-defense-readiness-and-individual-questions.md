# 16. Defense readiness và câu hỏi cá nhân

## Readiness verdict

**CONDITIONAL GO.** Core implementation đủ sâu để bảo vệ, evidence research có thể trình bày, và không có P0 được chứng minh. Chưa đạt GO vì release chưa sạch, live three-account security matrix/full-suite/demo rehearsal chưa hoàn tất [E-001](15-evidence-index.md#e-001--git-snapshot-và-trạng-thái-working-tree), [E-042](15-evidence-index.md#e-042--current-blocked-groups), [E-044](15-evidence-index.md#e-044--demo-acceptance-lịch-sử).

## Defense evidence packet tối thiểu

1. Release manifest: root/submodule SHA, dependency/config fingerprints, post-experiment label.
2. Architecture diagrams 02/03/04/06.
3. LMS-01..10 matrix đã giảng viên xác nhận.
4. Machine-readable offline test report + E2E screenshots.
5. Benchmark sample-flow, paired delta, agreement và limitations.
6. Contribution/alias confirmation sheet.
7. Demo runbook/fallback and no-secrets checklist.

## Câu hỏi chung hội đồng có thể hỏi

1. Tại sao gọi là tích hợp DeepTutor khi không dùng agent loop?
2. Config hybrid nhưng worker vector-only có mâu thuẫn không?
3. Làm sao chứng minh chunk thuộc đúng version/course, không chỉ dựa filename?
4. Moodle token cá nhân và service token khác nhau thế nào?
5. Vì sao all-or-nothing Quiz là đúng UX/integrity trade-off?
6. Hash/exact match có chứng minh câu hỏi đúng nghĩa không?
7. Vì sao RAG giảm 1 điểm và có phải retriever sai?
8. Tại sao benchmark chỉ còn 32 pairs; provider errors xử lý ra sao?
9. Hai evaluator có độc lập/human không?
10. Nếu Groq 429 trong demo thì hệ thống làm gì?
11. Quick-login có phải authentication bypass?
12. Moodle trường cần thay đổi gì về service/capability/policy?
13. Vì sao có KB orphan và có làm sai retrieval không?
14. Tests nào thật sự chạy trên code hiện tại?
15. Đóng góp mới của nhóm so với DeepTutor/Moodle/LlamaIndex là gì?

## Hoàng Bình Quân — AI/Quiz/Flashcard/benchmark

### Phải mở và giải thích

- `backend/services/ai/quiz_service.py:764`.
- `lms-dlu-demo/learning_generation.py:73,122`.
- `backend/services/ai/demo_chat_provider.py:12` và fallback/error mapping.
- Final benchmark reports/paired analysis.

### Câu hỏi chuyên sâu

1. Candidate-first ngăn model bịa answer span như thế nào?
2. Vì sao không tự thay correct answer để “cứu” câu hỏi?
3. Structural rejection, semantic rejection, not-evaluated counters khác gì?
4. `answer_not_unique` với Python expression/Unicode được normalize ra sao?
5. Retry nào được phép, vì sao grounding failure không retry vô hạn?
6. 422/413/429/502 khác nhau ở API/UI thế nào?
7. Deterministic validation không chứng minh semantic quality ở điểm nào?
8. 32 paired delta tính trên targets nào và xử lý missingness ra sao?
9. Weighted Cohen's κ dùng cho criterion nào; clarity κ thấp hơn nói gì?
10. Hãy mô tả một lỗi Quiz thực tế, root cause và regression test.

### Bằng chứng cá nhân tối thiểu

Chạy một offline candidate-binding test, mở sanitized telemetry một 422, giải thích một provider failure và một paired-analysis row—không xem điểm/ID mù trước review.

## Nguyễn Hồng Phúc Thọ — Moodle/Docker/authorization

### Phải mở và giải thích

- `deeptutor_integration/moodle_trust.py:59,68,435`.
- `lms-dlu-demo/course_query_auth.py:47`.
- `docker/moodle/compose.yml`.
- Lecturer capability/sync path.

### Câu hỏi chuyên sâu

1. Các REST functions nào dùng personal token, function nào cần service token?
2. App chống sửa `course_id`/`document_id` ở backend ra sao?
3. Tại sao CORS/localhost không phải authorization?
4. Download chống redirect/SSRF/HTML login page thế nào?
5. File update/delete ở Moodle hội tụ vào publication bằng cách nào?
6. Student/teacher role và capability khác nhau thế nào?
7. Empty course/non-PDF/no-permission trả trạng thái gì?
8. Khi chuyển Moodle trường, external service/capability/policy nào cần quản trị cấp?
9. Quick-login DPAPI bảo vệ gì và không bảo vệ gì?
10. Hãy chứng minh cross-course 403 bằng E2E không lộ token.

### Bằng chứng cá nhân tối thiểu

Ba `/auth/me` sanitized screenshots, course allow-list, một authorized download metadata và một unauthorized 403; exact Docker/Moodle build manifest.

## Lương Hữu Thiện — DeepTutor/KB/publication/integration

### Phải mở và giải thích

- `deeptutor_integration/verified_publication.py:31,89,125`.
- `full_source_adapter.py:50,58`; `full_source_worker.py:10,34`.
- `document_normalizer.py:66`; `verified_context.py:87`.
- DeepTutor settings/AGENTS and release manifest.

### Câu hỏi chuyên sâu

1. DeepTutor upstream có agent/memory gì, và demo dùng phần nào?
2. Vì sao active query vector-only dù settings ghi hybrid?
3. Source hash, artifact hash, content hash và snapshot/version hash khác nhau thế nào?
4. Publish replacement đảm bảo old ACTIVE không mất khi index fail ra sao?
5. Manifest chống stale/cross-version chunk thế nào?
6. Vì sao mỗi document version có physical KB riêng?
7. Hai non-ACTIVE KB dirs xuất hiện thế nào; cleanup an toàn ra sao?
8. Ledger locking/atomic write bảo vệ gì; contention risk ở đâu?
9. MarkItDown có thực sự tạo ACTIVE data không?
10. Hãy truy vết một query từ Streamlit đến node và trở lại citation.

### Bằng chứng cá nhân tối thiểu

Mở một ACTIVE ledger record metadata (không raw text), physical KB/version/manifest hashes, chạy historical validator và giải thích rollback path.

## Rehearsal checklist

- Mỗi thành viên trả lời 10 phút không đọc script.
- Một người đóng vai hội đồng hỏi về attribution, reduced benchmark và current test status.
- Không demo bằng tài khoản/token thật trên màn hình.
- Có bản offline của architecture, screenshots và benchmark charts.
- Nếu cloud fail, nói đúng provider/status và chuyển fallback/prerecorded evidence; không giả live.

## Điều kiện nâng lên GO

Clean release + confirmed contribution sheet + full bounded offline suite + three-account/two-course authorization E2E + successful Tutor/Quiz/Flashcard rehearsal + updated thesis/slide claims. Không cần xây full DeepTutor agent pipeline hoặc hoàn thành 280 calls để đạt GO, miễn giới hạn được công bố chính xác.

