# Kết quả semantic review đã khóa

| Criterion | Exact agreement | Quadratic weighted Cohen's kappa |
| --- | --- | ---: |
| correctness | 62/69 | 0.927 |
| relevance | 64/69 | 0.845 |
| clarity | 61/69 | 0.626 |
| completeness | 55/69 | 0.855 |

- Paired RAG − No-RAG: n=32, mean=-1.0.
- Không lấy trung bình giữa hai reviewer; bất đồng được xử lý bằng adjudication trail.

## Tổng hợp sau adjudication

- Mean total A: **5.609/8**; mean total B: **5.435/8**; mean final adjudicated: **5.420/8**.
- Có 29/69 response cần adjudication. A/B gốc được giữ trong private workspace; điểm cuối không phải trung bình hai AI.
- Groundedness và citation correctness: `UNVERIFIABLE` cho toàn bộ response vì selected evidence không được retained.

| Model | No-RAG n / mean | RAG n / mean |
| --- | ---: | ---: |
| Gemini Flash Lite | 8 / 7.000 | 8 / 4.750 |
| Groq Qwen3.8 27B | 8 / 6.750 | 8 / 4.625 |
| Ollama Llama3.2 3B | 8 / 4.750 | 8 / 5.125 |
| Ollama Qwen2.5 3B | 8 / 4.875 | 8 / 4.875 |
| OpenRouter Liquid | 4 / 6.000 | 1 / 8.000 |

OpenRouter không có pair success/success nên không thuộc paired comparison.

| Course | No-RAG n / mean | RAG n / mean |
| --- | ---: | ---: |
| INT1339 | 18 / 5.611 | 16 / 4.312 |
| INT2001 | 18 / 6.111 | 17 / 5.529 |

## Kết luận thực nghiệm

Trên 32 cặp đủ response, mean paired RAG − No-RAG là **−1.000/8**. Đây là kết quả AI-assisted, procedural-blinded; không phải hai giám khảo con người độc lập và không suy rộng ngoài tám câu được chọn theo thứ tự. Provider availability được báo cáo tách biệt, không tính error là đáp án sai.
