# Khôi phục đánh giá AI — thống kê kỹ thuật metadata-only

## Trạng thái: GO cho phân tích vận hành; NO-GO cho kết luận chất lượng

Phân tích này đọc offline 80 records thuộc phạm vi thu hẹp của `official-verified-28-r1`; không gọi provider, Moodle hay retrieval. Nó không đọc raw response vào báo cáo, không dùng `scores-a.jsonl` provisional và không mở blind key.

- Tám câu theo thứ tự: INT1339-01..04 và INT2001-01..04; 40 records mỗi học phần.
- 69/80 success, 11 provider errors; 32 matched RAG/No-RAG success/success.
- Có 4 success record với raw response khác displayed answer. Đây là metric hậu xử lý/UX, không phải quality score.
- Tổng error codes: `EMPTY_RESPONSE`=1, `HTTP_429`=10.
- Historical validator xác nhận 30/30 historical artifact hash; script này chỉ đọc `benchmark/runs-v2/official-verified-28-r1`.

## Provider availability và latency

Latency là `provider_latency_ms` của response success, không phải thời gian end-to-end và không phải accuracy.

| Target | Condition | Attempted | Success | Error | Success rate | Mean latency ms | Median latency ms | Error codes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| gemini:gemini-3.5-flash-lite | no-rag | 8 | 8 | 0 | 100% | 8203 | 7976 | — |
| gemini:gemini-3.5-flash-lite | rag | 8 | 8 | 0 | 100% | 7640 | 7609 | — |
| groq:qwen/qwen3.8-27b | no-rag | 8 | 8 | 0 | 100% | 2033 | 1828 | — |
| groq:qwen/qwen3.8-27b | rag | 8 | 8 | 0 | 100% | 6012 | 4508 | — |
| ollama:llama3.2:3b | no-rag | 8 | 8 | 0 | 100% | 20510 | 18187 | — |
| ollama:llama3.2:3b | rag | 8 | 8 | 0 | 100% | 36424 | 24485 | — |
| ollama:qwen2.5:3b | no-rag | 8 | 8 | 0 | 100% | 16844 | 14664 | — |
| ollama:qwen2.5:3b | rag | 8 | 8 | 0 | 100% | 34971 | 32235 | — |
| openrouter:liquid/lfm-2.5-2.6b:free | no-rag | 8 | 4 | 4 | 50% | 2848 | 2883 | HTTP_429=4 |
| openrouter:liquid/lfm-2.5-2.6b:free | rag | 8 | 1 | 7 | 12% | 3516 | 3516 | EMPTY_RESPONSE=1, HTTP_429=6 |

Biểu đồ: [success rate](official-verified-28-r1-success-rate.svg) và [provider latency](official-verified-28-r1-provider-latency.svg).

## Pairing, integrity và giới hạn

- 32 cặp hợp lệ chỉ gồm cùng course/question/provider/model có cả RAG và No-RAG success. OpenRouter không có pair đầy đủ; lỗi provider không được tính là knowledge failure.
- 80 target là duy nhất; tất cả `VERIFIED_ACTIVE`, `official_accuracy_eligible`, `temperature=0.1`, `max_tokens=1024`.
- Đây là mẫu tám câu được chọn theo thứ tự, không random và không đại diện cho benchmark 28/280-call. Không suy luận RAG−No-RAG về quality trước hai review semantic hợp lệ và adjudication.

## Semantic review cần hoàn tất

`scores-a.jsonl` hiện là **PROVISIONAL** vì script lịch sử dùng dictionary hard-coded; SHA-256 lịch sử được giữ nguyên và không được nhập vào pipeline mới. Cả Codex cloud lẫn ChatGPT cloud đều là chia sẻ sang dịch vụ AI bên ngoài. Quyền chia sẻ Moodle-derived question/reference/raw response chưa được chứng minh, vì vậy packet giữ `SHARING_REVIEW_REQUIRED` và mọi score semantic mới là `PENDING`.

Không có OS-level evaluator isolation: nếu dùng procedural blinding, hai lượt AI chỉ độc lập ở mức quy trình (packet/key tách và key không được mở trước review), không phải độc lập tuyệt đối.

Blind key lịch sử còn thiếu `question_id`, nên pipeline mới từ chối tính paired quality từ key đó. Khi (và chỉ khi) quyền xử lý được xác nhận, tạo **packet review mới** bằng `prepare_ai_assisted_evaluation.py`; packet mới thêm `question_id` vào coordinator key và schema `semantic-review-v1`, không sửa packet/key lịch sử.
