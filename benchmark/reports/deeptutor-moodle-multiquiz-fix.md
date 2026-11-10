# Sửa Quiz multi-question — INT2001 / S03 RESTful API and API Design

Ngày: 2026-10-27. Phạm vi: post-experiment demo build. Không gọi Groq/Moodle/retrieval mới và không sửa benchmark chính thức.

## Root cause

**CONFIRMED:** `QuizService.validate_and_parse_quiz` trước đây abort ngay khi gặp semantic grounding failure đầu tiên. Vì thế với batch hai câu mà câu đầu tiên invalid, telemetry ghi `validated_count=0`, `requested_count=2` và không hề đánh giá câu thứ hai. Con số `0/2` không có nghĩa là cả hai câu đã bị chứng minh invalid.

Đây là lỗi batch aggregation/observability, không phải bằng chứng rằng chapter retrieval hoặc Groq luôn hỏng khi sinh từ hai câu trở lên. Persistence vốn và vẫn là all-or-nothing: một semantic-invalid question khiến batch HTTP 422 và không tạo quiz.

## Luồng và scope

- `GenerationInput.count` được chuyển không đổi vào `QuizService.generate_grounded_quiz`; khác biệt 1/2 câu nằm ở instruction `Generate exactly N questions` và JSON expected count.
- Với `scope_mode=chapter`, router truyền selected `document_id` tới `VerifiedPublicationService.context`, lọc ACTIVE publication trước `adapter.retrieve`; source/chunk sau đó phải khớp document version, source reference và content hash manifest.
- Evidence snapshot tối đa 12 units và answer-span snapshot tối đa 40 spans. Không có nhánh giới hạn riêng cho count=2; prompt mới yêu cầu mỗi câu nhiều phải dùng `answer_span_id` khác nhau.
- Structural validation vẫn fail-fast. Semantic validation nay tiếp tục quét các câu có cấu trúc đủ điều kiện, đếm toàn batch, rồi raise error đầu tiên sau khi metadata `validated_count` và `rejected_count` đã đúng.

## Sửa áp dụng

1. Prompt yêu cầu Groq chọn một object `verified_answer_spans`, copy nguyên văn ID + text, không dịch/rút gọn/paraphrase, và dùng ID khác nhau cho từng câu trong batch.
2. Semantic validator không còn abort ngay; ví dụ valid+invalid trả `validated_count=1`, `requested_count=2`, `rejected_count=1`. Hai invalid trả `0/2`, `rejected_count=2`.
3. Không có question invalid nào đi qua persistence. HTTP semantic grounding vẫn 422, provider failure vẫn 502/503/504 theo contract cũ.
4. Streamlit xóa `work_quiz`, attempt, grade, review nếu request tạo Quiz lỗi, nên quiz cũ không hiển thị như kết quả vừa sinh.

## Tests

| Case | Result |
|---|---|
| 1 câu valid | PASS (regression hiện có) |
| 2 câu valid cùng evidence, span khác nhau | PASS (bao phủ bởi batch 3 valid) |
| 3 câu valid | PASS |
| 1 valid + 1 invalid | PASS; 1/2, rejected=1 |
| 2 invalid | PASS; 0/2, rejected=2 |
| Span ID valid nhưng text đáp án khác | PASS; rejected |
| ID sai nhưng text duy nhất đúng | PASS; recovery fail-closed |
| Unicode/presentation-only spelling | PASS |
| Chapter scope / wrong active chapter | PASS từ regression router có sẵn; không rerun do integration fixture sandbox treo |

Lệnh chọn lọc: `pytest -q tests/ai/test_quiz_semantic_grounding.py -k 'three_evidence_first or batch_semantic or answer_span_first'` → **6 passed**. `py_compile` và `git diff --check` PASS.

## Kết luận

**CONDITIONAL GO.** Offline validator giờ xử lý đúng multi-question batch và telemetry không còn đánh đồng “câu đầu fail” với “mọi câu fail”. Cần một E2E Groq tối thiểu sau khi demo account/config sẵn sàng: chọn S03, request 2 câu, kiểm tra một correlation log an toàn gồm source scope, requested/validated/rejected count, evidence/span IDs và persistence status. Không retry tự động, không tăng token budget hoặc cloud-call count.
