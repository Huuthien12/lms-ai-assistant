# Điều tra Quiz grounding — S03 RESTful API and API Design

Ngày: 2026-10-27. Điều tra offline; không gọi Groq, Moodle, retrieval mới hay benchmark.

## Kết luận có bằng chứng

PDF `S03_Restful_API_and_API_Design.pdf` hiện có một publication **ACTIVE** tại `INT2001`/`lms-int2001`, với document version `2f47e4a3d11f486d988c409677f8d495`. Đây là metadata ledger cục bộ, không phải evidence được truy xuất lại.

Thông báo UI được nêu chỉ xuất hiện cho code `QUIZ_ANSWER_SPAN_MISMATCH`. Code này chỉ được tạo sau khi validator đã:

1. tìm đúng một `evidence_id` trong evidence snapshot;
2. tìm đúng một `answer_span_id` thuộc evidence đó;
3. xác nhận source ID thuộc source metadata của retrieval;
4. so sánh option đúng do Groq sinh với text của span và thấy chúng khác ngoài khác biệt Unicode NFC/hoa-thường/khoảng trắng.

Vì vậy đây không phải `answer_span_not_in_evidence`; bản sửa trước chỉ khôi phục trường hợp ID span sai nhưng text đáp án khớp duy nhất một span. Nó không thể, và không nên, chấp nhận đáp án khác span đã xác minh.

## Giá trị của request lịch sử

| Trường | Trạng thái |
|---|---|
| requested_count | CONFIRMED = 3 (từ yêu cầu người dùng) |
| failure reason | CONFIRMED = `answer_span_mismatch` (từ message UI/code mapping) |
| validated_count | UNVERIFIABLE: event record lịch sử không có |
| evidence_id | UNVERIFIABLE: không được log trước thay đổi này |
| answer_span_id | UNVERIFIABLE: không được log trước thay đổi này |
| selected chunk IDs/content | UNVERIFIABLE: không có private snapshot của request này |

Không có dữ liệu để kết luận đáp án Groq là kiến thức ngoài evidence hay paraphrase hợp lệ bị từ chối. Hai khả năng này đều sinh cùng failure reason; validator hiện cố ý không dùng semantic similarity để tránh chấp nhận đáp án không có căn cứ.

## Chapter scope và retrieval

Khi UI gửi `scope_mode=chapter`, router truyền `document_id=request.selected_document_id` vào `VerifiedPublicationService.context`. Service lọc ACTIVE records theo đúng `document_id` **trước** khi gọi `adapter.retrieve`; nếu không ACTIVE, request dừng bằng `invalid_chapter` trước retrieval. Sau retrieval, mỗi chunk phải khớp publication reference, document version, source reference, chunk manifest và content hash.

Do không chạy retrieval lại và không có snapshot request cũ, không thể chứng minh trực tiếp selected chunks của S03 hoặc loại trừ hoàn toàn thiếu coverage. Không có bằng chứng retriever trộn tài liệu khác hay tự thân bị lỗi.

## Sửa áp dụng

- Prompt Quiz nay bắt buộc Groq copy nguyên dạng `answer_span_id` và `text` từ một object `verified_answer_spans`; cấm dịch, mở rộng, rút gọn hoặc diễn đạt lại đáp án.
- Telemetry semantic tương lai chứa `evidence_id` và `answer_span_id` dạng allow-list, cùng reason/count; không chứa raw evidence, prompt, token hoặc đáp án.
- `QUIZ_ANSWER_SPAN_MISMATCH` vẫn là HTTP 422 nghiệp vụ, không phải 502 provider error.
- Khi generate Quiz thất bại, Streamlit xóa `work_quiz`, attempt, grade và review cũ trước khi báo lỗi; không thể hiển thị quiz cũ như kết quả vừa tạo.

## Regression tests

`5 passed` (semantic span mismatch, presentation-only spelling, bad-ID recovery, Unicode span và bộ evidence-first đủ 3 câu). `py_compile` và `git diff --check` PASS.

## Cần kiểm tra E2E sau này

Thực hiện một request chapter S03 có correlation ID mới, rồi chỉ đọc telemetry an toàn để ghi nhận `validated_count`, `evidence_id`, `answer_span_id`, source scope và status. Nếu reason vẫn là mismatch, so sánh nội bộ đúng span-vs-option theo access control để phân biệt paraphrase với đáp án ngoài evidence; không nới validator và không retry cloud tự động.
