# Audit tập con cân bằng — official-verified-28-r1

## Phạm vi

Kế hoạch ban đầu là 280 lượt. Sau khi dừng, run ghi 130 records: 111 success và 19 provider errors. Audit này chọn trước tám câu `INT1339-01..04` và `INT2001-01..04`, cả RAG/No-RAG và năm target cố định: 80 records kỳ vọng/80 records hiện diện. Đây là phạm vi thực nghiệm thu hẹp, không phải benchmark 280 lượt hoàn thành.

## Integrity

- Không duplicate target.
- Tám RAG comparison groups đều `valid`.
- Tất cả question trong subset `VERIFIED_ACTIVE` và `official_accuracy_eligible`.
- Config baseline giữ `temperature=0.1`, `max_tokens=1024`, timeout 180; RAG provenance đạt schema record/group hiện hữu.
- Historical validator xác nhận 30/30 hash artifacts.

## Availability theo model × condition

| Model | No-RAG success / 8 | RAG success / 8 | Error codes |
| --- | ---: | ---: | --- |
| Ollama Qwen2.5 3B | 8 | 8 | — |
| Ollama Llama3.2 3B | 8 | 8 | — |
| Gemini Flash Lite | 8 | 8 | — |
| Groq Qwen3.8 27B | 8 | 8 | — |
| OpenRouter Liquid | 4 | 1 | No-RAG: 4 HTTP_429; RAG: 6 HTTP_429, 1 EMPTY_RESPONSE |

Subset có 69 success và 11 provider errors. Provider errors là availability outcomes, không phải correctness failures.

## Pairing và postprocessing

- Có 32 matched pairs với cả RAG và No-RAG success: tám câu × bốn model không lỗi.
- Tám pair OpenRouter thiếu ít nhất một condition, nên loại khỏi paired comparison chính và báo cáo availability riêng.
- Bốn success records có `raw_response != displayed_answer`; raw/displayed phải được đánh dấu rõ khi chấm.

50 INT1339 No-RAG records dư ngoài 20 INT1339 RAG records được giữ là supplementary availability/response data; không trộn vào paired analysis chính.

### Danh sách pair hợp lệ

Mỗi question dưới đây có pair success/success cho: Ollama Qwen2.5 3B, Ollama Llama3.2 3B, Gemini Flash Lite và Groq Qwen3.8 27B.

| Course | Questions |
| --- | --- |
| INT1339 | int1339-v2-01, int1339-v2-02, int1339-v2-03, int1339-v2-04 |
| INT2001 | int2001-v2-01, int2001-v2-02, int2001-v2-03, int2001-v2-04 |

OpenRouter Liquid không có success/success pair trong subset: mỗi question thiếu ít nhất một condition.

## Chấm điểm

Private blind-review files chứa 69 raw responses, rubric trống và key tách riêng. Hai evaluator độc lập chấm correctness, relevance, clarity, completeness (mỗi mục 0–2), cùng groundedness/citation riêng cho RAG. Không tính score cho API error; không suy luận accuracy trước human scoring.

Sau chấm: khóa phiếu, hợp nhất theo blind code, kiểm bất đồng, adjudicate, sau đó join private key để tính paired RAG–No-RAG chỉ trên 32 matched pairs. Báo cáo median/mean, paired differences, refusal và groundedness riêng; không tổng quát hóa ngoài tám câu được chọn theo thứ tự.

## Giới hạn trình bày

- Mẫu nhỏ, question selection là bốn câu đầu mỗi course, không random và không đại diện toàn bộ 28 câu verified.
- OpenRouter availability lệch mạnh theo condition; không diễn giải nó là knowledge quality.
- Official run bị dừng trước 280 lượt; không gọi là completed benchmark.
- RAG evidence strictness, retrieval coverage và display fallback là confound/metric tách biệt; không gộp thành một accuracy duy nhất.
