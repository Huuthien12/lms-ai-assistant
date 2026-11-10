# Thống kê kỹ thuật — official-verified-28-r1

## Phạm vi và xác nhận dữ liệu

- Đọc offline từ `benchmark/runs-v2/official-verified-28-r1`; không có request provider/Moodle nào được thực hiện.
- Tổng: **40** provider records; **33 success**, **7 error**.
- No-RAG: **17 success**, **3 error**. RAG: **16 success**, **4 error**.
- Không có duplicate theo `(course_id, question_id, condition, provider, model)`; toàn bộ record là `VERIFIED_ACTIVE`.
- Toàn bộ record có `temperature=0.1` và `max_tokens=1024`.

## Tỷ lệ thành công, lỗi và latency provider

Latency là `provider_latency_ms` của **response success**, không phải thời gian RAG end-to-end. Success rate có mẫu số là mọi record đã lập lịch ở ô đó; nó không phải accuracy.

| Target | Condition | Attempted | Success | Error | Success rate | Mean provider latency (ms) | Median provider latency (ms) | Error codes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| gemini:gemini-3.5-flash-lite | no-rag | 4 | 4 | 0 | 100% | 6851 | 6578 | — |
| gemini:gemini-3.5-flash-lite | rag | 4 | 4 | 0 | 100% | 6613 | 6555 | — |
| groq:qwen/qwen3.8-27b | no-rag | 4 | 4 | 0 | 100% | 2254 | 1828 | — |
| groq:qwen/qwen3.8-27b | rag | 4 | 4 | 0 | 100% | 9894 | 9312 | — |
| ollama:llama3.2:3b | no-rag | 4 | 4 | 0 | 100% | 12508 | 13710 | — |
| ollama:llama3.2:3b | rag | 4 | 4 | 0 | 100% | 16254 | 18016 | — |
| ollama:qwen2.5:3b | no-rag | 4 | 4 | 0 | 100% | 10985 | 11836 | — |
| ollama:qwen2.5:3b | rag | 4 | 4 | 0 | 100% | 18859 | 18297 | — |
| openrouter:liquid/lfm-2.5-2.6b:free | no-rag | 4 | 1 | 3 | 25% | 1781 | 1781 | HTTP_429=3 |
| openrouter:liquid/lfm-2.5-2.6b:free | rag | 4 | 0 | 4 | 0% | NA | NA | EMPTY_RESPONSE=1, HTTP_429=3 |

Tổng lỗi: `EMPTY_RESPONSE`=1, `HTTP_429`=6.

## RAG comparison groups

Event cuối cùng của bốn group RAG đều `valid`, với `target_count=5` và `provider_calls=5`:

| Course | Question | Status | Target count | Provider calls |
| --- | --- | --- | ---: | ---: |
| INT1339 | int1339-v2-01 | valid | 5 | 5 |
| INT1339 | int1339-v2-02 | valid | 5 | 5 |
| INT2001 | int2001-v2-01 | valid | 5 | 5 |
| INT2001 | int2001-v2-02 | valid | 5 | 5 |

## Cặp RAG/No-RAG đầy đủ

Có **16** cặp success/success đầy đủ; các cặp này mới đủ điều kiện cho so sánh trong-cùng-model/cùng-câu. OpenRouter có một success nhưng không tạo được cặp đầy đủ:

- `INT2001/int2001-v2-01/no-rag` — `openrouter:liquid/lfm-2.5-2.6b:free`

| Course | Question | Target |
| --- | --- | --- |
| INT1339 | int1339-v2-01 | gemini:gemini-3.5-flash-lite |
| INT1339 | int1339-v2-01 | groq:qwen/qwen3.8-27b |
| INT1339 | int1339-v2-01 | ollama:llama3.2:3b |
| INT1339 | int1339-v2-01 | ollama:qwen2.5:3b |
| INT1339 | int1339-v2-02 | gemini:gemini-3.5-flash-lite |
| INT1339 | int1339-v2-02 | groq:qwen/qwen3.8-27b |
| INT1339 | int1339-v2-02 | ollama:llama3.2:3b |
| INT1339 | int1339-v2-02 | ollama:qwen2.5:3b |
| INT2001 | int2001-v2-01 | gemini:gemini-3.5-flash-lite |
| INT2001 | int2001-v2-01 | groq:qwen/qwen3.8-27b |
| INT2001 | int2001-v2-01 | ollama:llama3.2:3b |
| INT2001 | int2001-v2-01 | ollama:qwen2.5:3b |
| INT2001 | int2001-v2-02 | gemini:gemini-3.5-flash-lite |
| INT2001 | int2001-v2-02 | groq:qwen/qwen3.8-27b |
| INT2001 | int2001-v2-02 | ollama:llama3.2:3b |
| INT2001 | int2001-v2-02 | ollama:qwen2.5:3b |

## Diễn giải an toàn

- `success` chỉ xác nhận provider trả response được harness chấp nhận; **không tương đương factual accuracy hoặc chất lượng học thuật**.
- 33 response success được chuyển sang hai phiếu chấm mù độc lập. Điểm 0–8 chỉ được hình thành sau khi người chấm điền rubric.
- Chỉ so sánh RAG/No-RAG ở bảng kết quả học thuật cho 16 cặp đầy đủ; giữ riêng success rate, lỗi, latency và điểm chất lượng.
